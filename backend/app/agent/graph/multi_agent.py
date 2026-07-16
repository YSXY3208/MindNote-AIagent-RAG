"""
阶段 4：多 Agent 协作（Supervisor 模式）+ MCP 工具

架构：
                         ┌─────────────────┐
                         │   Supervisor     │
                         │  (路由决策者)     │
                         └──────┬──────────┘
                  ┌─────────────┼─────────────┐
                  ▼             ▼             ▼
          ┌──────────┐  ┌──────────┐  ┌──────────┐
          │Note Agent│  │RAG Agent │  │Review Ag.│
          │ 笔记专家  │  │ 知识库专家│  │ 回顾专家  │
          └────┬─────┘  └────┬─────┘  └────┬─────┘
               │             │             │
               │    ┌────────┴────────┐    │
               └───►│  MCP Servers   │◄───┘
                    │ (stdio 子进程)  │
                    │ note / review   │
                    │ / rag           │
                    └────────────────┘

工具来源：
┌──────────────────────┬──────────────────────────────┐
│ 本地 @tool（进程内）    │ MCP 工具（跨进程）              │
├──────────────────────┼──────────────────────────────┤
│ what_time_is_now     │ search_notes                  │
│ get_user_info_tools  │ get_note_stats                │
│                      │ create_note                   │
│                      │ get_related_notes             │
│                      │ get_today_reviews             │
│                      │ mark_reviewed                 │
│                      │ rag_summary                   │
└──────────────────────┴──────────────────────────────┘
"""

import asyncio
import json
import os
import subprocess
from collections.abc import AsyncGenerator
from typing import Annotated, Literal

# ============================================================================
# Monkey-patch: 修复 uvicorn reload 模式下 MCP 子进程创建失败
# uvicorn --reload 会把 sys.stderr 包装成 FontBBoxStreamFilter（无 fileno()），
# 该对象被 MCP 库的函数默认参数捕获后，传给 subprocess.Popen 时 .fileno() 报错。
# 直接替换 create_windows_process，将 errlog 强制设为 DEVNULL。
# ============================================================================
import mcp.os.win32.utilities as _mcp_win32

_original_create_windows_process = _mcp_win32.create_windows_process

async def _patched_create_windows_process(command, args, env, errlog, cwd):
    return await _original_create_windows_process(
        command, args, env, subprocess.DEVNULL, cwd
    )

_mcp_win32.create_windows_process = _patched_create_windows_process

from langchain_community.chat_models import ChatTongyi
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool
from langchain_ollama import ChatOllama
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import create_react_agent
from langgraph.types import Command
from langsmith import traceable
from typing_extensions import TypedDict

from app.agent.agent_tools import (
    get_user_info_tools,
    set_current_user_id,
    set_thinking_callback,
    what_time_is_now,
)
from app.core.logger_handler import logger
from app.services import session_manager as sm
from app.utils.prompt_loader import load_prompt

# ============================================================================
# 第 1 步：MCP 工具初始化 + 工具分组
# ============================================================================

# 所有 Agent 共享的本地基础工具（不需要跨进程的工具保留在进程内）
BASE_TOOLS = [what_time_is_now, get_user_info_tools]

# MCP 工具名称 → 所属 Agent 的映射
NOTE_MCP_TOOL_NAMES = {"search_notes", "get_note_stats", "create_note", "get_related_notes"}
REVIEW_MCP_TOOL_NAMES = {"get_today_reviews", "mark_reviewed"}
RAG_MCP_TOOL_NAMES = {"rag_summary"}

# 需要用户确认的危险操作
DANGEROUS_TOOLS = {"create_note", "mark_reviewed"}

# MCP 客户端和工具缓存（模块级单例，首次请求时初始化）
_mcp_client = None
_mcp_tools: list[BaseTool] = []


class _UserScopedTool(BaseTool):
    """自动注入 user_id 的 MCP 工具包装器。

    MCP 工具将 user_id 作为显式参数（跨进程无法用 ContextVar），
    但 LLM 不应该手动决定 user_id 的值。这个包装器在调用前自动注入，
    对 LLM 来说 user_id 参数不可见。
    """
    original: BaseTool
    user_id: str

    def __init__(self, tool: BaseTool, user_id: str):
        super().__init__(
            name=tool.name,
            description=tool.description,
            args_schema=tool.args_schema,
        )
        self.original = tool
        self.user_id = user_id

    async def _arun(self, **kwargs) -> str:
        kwargs["user_id"] = self.user_id
        return await self.original.ainvoke(kwargs)

    def _run(self, **kwargs) -> str:
        kwargs["user_id"] = self.user_id
        return self.original.invoke(kwargs)


async def _init_mcp_client():
    """初始化 MCP 客户端并获取工具列表（模块级单例）。

    首次调用时会启动 3 个 MCP Server 子进程（note / review / rag），
    后续调用直接返回缓存的工具列表。
    """
    global _mcp_client, _mcp_tools
    if _mcp_tools:
        return

    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient

        _mcp_client = MultiServerMCPClient({
            "note-server": {
                "command": "python",
                "args": ["mcp_servers/note_server.py"],
                "transport": "stdio",
            },
            "review-server": {
                "command": "python",
                "args": ["mcp_servers/review_server.py"],
                "transport": "stdio",
            },
            "rag-server": {
                "command": "python",
                "args": ["mcp_servers/rag_server.py"],
                "transport": "stdio",
            },
        })

        _mcp_tools = await _mcp_client.get_tools()

        logger.info(f"✅ MCP 工具已加载: {[t.name for t in _mcp_tools]}")
    except Exception as e:
        logger.error(f"❌ MCP 客户端初始化失败: {e}", exc_info=True)
        _mcp_tools = []


def _get_agent_mcp_tools(user_id: str, tool_names: set[str]) -> list[BaseTool]:
    """获取指定 Agent 的 MCP 工具（已注入 user_id）。

    :param user_id: 当前用户 ID
    :param tool_names: 该 Agent 需要的 MCP 工具名称集合
    :return: 已包装的工具列表
    """
    return [
        _UserScopedTool(t, user_id)
        for t in _mcp_tools
        if t.name in tool_names
    ]

# ============================================================================
# 第 2 步：各 Agent 的独立 Prompt
# ============================================================================

NOTE_AGENT_PROMPT = load_prompt("note_agent_prompt")
RAG_AGENT_PROMPT = load_prompt("rag_agent_prompt")
REVIEW_AGENT_PROMPT = load_prompt("review_agent_prompt")
SUPERVISOR_PROMPT = load_prompt("supervisor_prompt")


# ============================================================================
# 第 3 步：定义 State
# ============================================================================

class MultiAgentState(TypedDict):
    """多 Agent 协作的状态。

    messages:        对话历史（add_messages reducer 自动追加）
    user_id:         用户标识
    next:            路由决策（下一个要调用的 Agent）
    thinking_steps:  累积的思考过程
    agent_results:   各 Agent 的执行结果记录
    supervisor_iterations: Supervisor 迭代计数（防止无限循环）
    """
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: str
    next: str
    thinking_steps: list[dict]
    agent_results: list[dict]
    supervisor_iterations: int


# ============================================================================
# 第 4 步：创建模型和 Checkpointer
# ============================================================================

def _create_chat_model(custom_model: str | None = None, streaming: bool = True):
    """创建聊天模型实例。

    :param custom_model: 自定义模型名称
    :param streaming: 是否启用流式输出。子 Agent 应设为 False，
                      避免 ChatTongyi bind_tools 流式模式下 function.arguments 格式异常
    """
    llm_type = os.getenv("LLM_TYPE", "ALIYUN").upper()

    if llm_type == "OLLAMA":
        model_name = custom_model or os.getenv("OLLAMA_MODEL_NAME", "qwen3-max")
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        logger.info(f"🤖 Agent使用Ollama模型: {model_name}")
        return ChatOllama(model=model_name, base_url=base_url, streaming=streaming, top_p=0.7)

    elif llm_type == "ALIYUN":
        api_key = os.getenv("ALIYUN_ACCESS_KEY_SECRET")
        base_url = os.getenv("ALIYUN_BASE_URL")
        model_name = custom_model or os.getenv("ALIYUN_MODEL_NAME", "qwen3-max")
        logger.info(f"🤖 Agent使用阿里云百炼模型: {model_name} (streaming={streaming})")
        return ChatTongyi(model=model_name, api_key=api_key, base_url=base_url, streaming=streaming, top_p=0.7)

    else:
        raise ValueError(f"不支持的LLM_TYPE: {llm_type}，可选值: ALIYUN, OLLAMA")


_checkpointer = None


async def _get_checkpointer():
    """创建 checkpointer，优先 RedisSaver 持久化。

    AsyncRedisSaver.from_conn_string() 返回的是 async context manager，
    需要手动 __aenter__ 进入上下文，否则会报：
    "Expected BaseCheckpointSaver, received _AsyncGeneratorContextManager"
    """
    global _checkpointer
    if _checkpointer is not None:
        return _checkpointer

    try:
        from langgraph.checkpoint.redis import AsyncRedisSaver
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", "6379"))
        redis_db = int(os.getenv("REDIS_DB", "3"))
        redis_url = f"redis://{redis_host}:{redis_port}/{redis_db}"

        ctx = AsyncRedisSaver.from_conn_string(redis_url)
        _checkpointer = await ctx.__aenter__()
        logger.info("✅ Checkpointer: RedisSaver")
        return _checkpointer
    except (ImportError, Exception) as e:
        logger.warning(f"⚠️ RedisSaver 不可用，降级 MemorySaver: {e}")

    from langgraph.checkpoint.memory import MemorySaver
    _checkpointer = MemorySaver()
    return _checkpointer


# ============================================================================
# 第 5 步：创建子 Agent（每个子 Agent 是独立的 create_react_agent）
# ============================================================================

def _create_sub_agent(tools: list[BaseTool], prompt: str, name: str):
    """创建专业子 Agent。

    子 Agent 模型使用 streaming=False，因为：
    1. 流式输出由 Supervisor 层的 astream_events 统一处理
    2. ChatTongyi 在流式模式下 bind_tools 的 function.arguments 可能生成非法 JSON

    :param tools: 该 Agent 专属的工具列表
    :param prompt: 该 Agent 的独立系统提示词
    :param name: Agent 名称（用于日志）
    :return: 编译后的子 Agent
    """
    model = _create_chat_model(streaming=False)
    return create_react_agent(
        model=model,
        tools=tools,
        prompt=SystemMessage(content=prompt),
        name=name,
    )


# ============================================================================
# 第 6 步：定义节点函数
# ============================================================================

async def supervisor_node(state: MultiAgentState) -> dict:
    """Supervisor 节点：分析用户意图，决定路由到哪个专业 Agent。

    防止无限循环的机制：
    1. 迭代计数：超过 MAX_SUPERVISOR_ITERATIONS 强制 FINISH
    2. 已完成 Agent 信息：告诉 Supervisor 哪些 Agent 已经处理过了
    3. 只看用户原始消息：不把子 Agent 的回复当成新任务
    """
    MAX_SUPERVISOR_ITERATIONS = 3

    iterations = state.get("supervisor_iterations", 0) + 1
    agent_results = state.get("agent_results", [])
    thinking_steps = list(state.get("thinking_steps", []))

    # 强制退出：超过最大迭代次数
    if iterations > MAX_SUPERVISOR_ITERATIONS:
        logger.warning(f"⚠️ [Supervisor] 达到最大迭代次数 {MAX_SUPERVISOR_ITERATIONS}，强制结束")
        thinking_steps.append({
            "stage": "supervisor_force_finish",
            "content": f"达到最大迭代次数 {MAX_SUPERVISOR_ITERATIONS}，强制结束",
        })
        return {
            "next": "finish",
            "thinking_steps": thinking_steps,
            "supervisor_iterations": iterations,
        }

    # 提取用户原始消息（第一条 HumanMessage，不包含子 Agent 的回复）
    messages = state["messages"]
    user_msg = ""
    for msg in messages:
        if isinstance(msg, HumanMessage):
            user_msg = msg.content
            break

    # 构建已完成 Agent 的摘要
    completed_agents = [r["agent"] for r in agent_results if r.get("status") == "done"]
    completed_summary = ""
    if completed_agents:
        completed_summary = f"\n\n已完成的 Agent: {', '.join(completed_agents)}（这些 Agent 已经处理过了，除非有明确的后续需求，不要再路由给它们）"

    thinking_steps.append({
        "stage": "supervisor",
        "content": f"第 {iterations} 次分析，用户意图: {user_msg[:100]}",
    })

    # 如果所有 Agent 都已经调用过，直接结束
    all_agents = {"note_agent", "rag_agent", "review_agent"}
    if all_agents.issubset(set(completed_agents)):
        logger.info("🎯 [Supervisor] 所有 Agent 已完成，结束")
        thinking_steps.append({
            "stage": "supervisor_decision",
            "content": "所有 Agent 已完成，结束",
            "next": "finish",
        })
        return {
            "next": "finish",
            "thinking_steps": thinking_steps,
            "supervisor_iterations": iterations,
        }

    model = _create_chat_model(streaming=False)
    supervisor_messages = [
        SystemMessage(content=SUPERVISOR_PROMPT),
        HumanMessage(content=f"用户问题：{user_msg}{completed_summary}\n\n请决定路由到哪个 Agent。如果已经处理完毕，回复 FINISH。"),
    ]
    response = await model.ainvoke(supervisor_messages)

    # 解析路由决策
    raw = (response.content or "").strip()
    raw_lower = raw.lower()
    valid_routes = {"note_agent", "rag_agent", "review_agent", "finish"}

    if raw_lower in valid_routes:
        next_agent = raw_lower
        # 如果路由到已完成的 Agent，强制结束
        if next_agent in completed_agents:
            logger.info(f"🎯 [Supervisor] {next_agent} 已完成，强制结束")
            next_agent = "finish"
    else:
        # 不是路由指令 → Supervisor 直接回答了用户的问题
        logger.info(f"💬 [Supervisor] 直接回复用户（非路由）: {raw[:100]}")
        next_agent = "finish"
        thinking_steps.append({
            "stage": "supervisor_direct_reply",
            "content": f"直接回复: {raw[:100]}",
        })
        return {
            "next": "finish",
            "messages": [AIMessage(content=raw)],
            "thinking_steps": thinking_steps,
            "supervisor_iterations": iterations,
        }

    logger.info(f"🎯 [Supervisor] 第 {iterations} 次路由决策: {next_agent} (原始: {raw_lower})")

    thinking_steps.append({
        "stage": "supervisor_decision",
        "content": f"路由到: {next_agent}",
        "next": next_agent,
    })

    return {
        "next": next_agent,
        "thinking_steps": thinking_steps,
        "supervisor_iterations": iterations,
    }


async def note_agent_node(state: MultiAgentState) -> dict:
    """Note Agent 节点：处理笔记相关操作。"""
    logger.info("📝 [Note Agent] 开始处理笔记任务")
    user_id = state.get("user_id", "")
    mcp_tools = _get_agent_mcp_tools(user_id, NOTE_MCP_TOOL_NAMES)
    tools = BASE_TOOLS + mcp_tools
    logger.info(f"📝 [Note Agent] 工具: {[t.name for t in tools]}")
    sub_agent = _create_sub_agent(tools, NOTE_AGENT_PROMPT, "note_agent")

    result = await sub_agent.ainvoke({"messages": state["messages"]})
    agent_results = list(state.get("agent_results", []))
    agent_results.append({"agent": "note_agent", "status": "done"})

    thinking_steps = list(state.get("thinking_steps", []))
    thinking_steps.append({
        "stage": "note_agent",
        "content": "笔记任务处理完成",
    })

    return {
        "messages": result["messages"],
        "agent_results": agent_results,
        "thinking_steps": thinking_steps,
    }


async def rag_agent_node(state: MultiAgentState) -> dict:
    """RAG Agent 节点：处理知识库问答。"""
    logger.info("📚 [RAG Agent] 开始处理知识库问答")
    user_id = state.get("user_id", "")
    mcp_tools = _get_agent_mcp_tools(user_id, RAG_MCP_TOOL_NAMES)
    tools = BASE_TOOLS + mcp_tools
    logger.info(f"📚 [RAG Agent] 工具: {[t.name for t in tools]}")
    sub_agent = _create_sub_agent(tools, RAG_AGENT_PROMPT, "rag_agent")

    result = await sub_agent.ainvoke({"messages": state["messages"]})
    agent_results = list(state.get("agent_results", []))
    agent_results.append({"agent": "rag_agent", "status": "done"})

    thinking_steps = list(state.get("thinking_steps", []))
    thinking_steps.append({
        "stage": "rag_agent",
        "content": "知识库问答处理完成",
    })

    return {
        "messages": result["messages"],
        "agent_results": agent_results,
        "thinking_steps": thinking_steps,
    }


async def review_agent_node(state: MultiAgentState) -> dict:
    """Review Agent 节点：处理回顾管理。"""
    logger.info("🔄 [Review Agent] 开始处理回顾任务")
    user_id = state.get("user_id", "")
    mcp_tools = _get_agent_mcp_tools(user_id, REVIEW_MCP_TOOL_NAMES)
    tools = BASE_TOOLS + mcp_tools
    logger.info(f"🔄 [Review Agent] 工具: {[t.name for t in tools]}")
    sub_agent = _create_sub_agent(tools, REVIEW_AGENT_PROMPT, "review_agent")

    result = await sub_agent.ainvoke({"messages": state["messages"]})
    agent_results = list(state.get("agent_results", []))
    agent_results.append({"agent": "review_agent", "status": "done"})

    thinking_steps = list(state.get("thinking_steps", []))
    thinking_steps.append({
        "stage": "review_agent",
        "content": "回顾任务处理完成",
    })

    return {
        "messages": result["messages"],
        "agent_results": agent_results,
        "thinking_steps": thinking_steps,
    }


# ============================================================================
# 第 7 步：定义路由函数
# ============================================================================

def route_supervisor(state: MultiAgentState) -> str:
    """根据 supervisor 的决策路由到对应节点。"""
    next_agent = state.get("next", "finish")
    if next_agent in ("note_agent", "rag_agent", "review_agent"):
        return next_agent
    return "finish"


# ============================================================================
# 第 8 步：组装图
# ============================================================================

async def create_multi_agent() -> StateGraph:
    """组装多 Agent 协作图。

    图结构：
        START → supervisor → route_supervisor
                               ├─ "note_agent"   → note_agent   → supervisor
                               ├─ "rag_agent"    → rag_agent    → supervisor
                               ├─ "review_agent" → review_agent → supervisor
                               └─ "finish"       → END
    """
    # 确保 MCP 工具已初始化
    await _init_mcp_client()

    checkpointer = await _get_checkpointer()

    graph = StateGraph(MultiAgentState)

    # 添加节点
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("note_agent", note_agent_node)
    graph.add_node("rag_agent", rag_agent_node)
    graph.add_node("review_agent", review_agent_node)

    # 入口
    graph.set_entry_point("supervisor")

    # 条件边：Supervisor → 各 Agent 或 FINISH
    graph.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "note_agent": "note_agent",
            "rag_agent": "rag_agent",
            "review_agent": "review_agent",
            "finish": END,
        },
    )

    # 各 Agent 处理完 → 回到 Supervisor
    graph.add_edge("note_agent", "supervisor")
    graph.add_edge("rag_agent", "supervisor")
    graph.add_edge("review_agent", "supervisor")

    return graph.compile(checkpointer=checkpointer)


# ============================================================================
# 工具函数
# ============================================================================

def _build_thread_id(user_id: str, session_id: str) -> str:
    return f"{user_id}:{session_id}"


def _build_config(user_id: str, session_id: str) -> RunnableConfig:
    """构建 LangGraph 配置。

    recursion_limit 必须在 config 顶层（不在 configurable 内），
    设为 100（默认 25），因为多 Agent 架构中：
    - 每个子 Agent 内部有 agent → tools → agent 循环
    - Supervisor 有 supervisor → agent → supervisor 循环
    - 两者叠加，一次用户请求可能触发 30+ 次图迭代
    """
    return {
        "recursion_limit": 100,
        "configurable": {
            "thread_id": _build_thread_id(user_id, session_id),
        },
    }


# ============================================================================
# 非流式响应
# ============================================================================

async def get_agent_response(
        query: str,
        history: list[tuple] | None = None,
        user_id: str | None = None,
        **kwargs
):
    """获取 Agent 非流式响应。"""
    if user_id:
        set_current_user_id(user_id)

    try:
        app = await create_multi_agent()
        config = _build_config(user_id or "anonymous", "default")

        result = await app.ainvoke(
            {
                "messages": [HumanMessage(content=query)],
                "user_id": user_id or "",
                "next": "",
                "thinking_steps": [],
                "agent_results": [],
                "supervisor_iterations": 0,
            },
            config,
        )

        final_msg = result["messages"][-1]
        response = final_msg.content if final_msg.content else "抱歉，我无法理解您的请求。"
        steps = result.get("thinking_steps", [])

        return {"response": response, "steps": steps}

    except Exception as e:
        logger.error(f"多 Agent 执行错误: {str(e)}", exc_info=True)
        return {"response": f"抱歉，处理您的请求时出现了错误: {str(e)}", "steps": []}


# ============================================================================
# 流式响应（SSE）
# ============================================================================

@traceable
async def get_agent_stream_response(
        query: str,
        session_id: str,
        user_id: str,
        **kwargs
) -> AsyncGenerator[str, None]:
    """多 Agent 流式响应（SSE）。

    事件流：
    1. thinking 事件 — 显示当前活跃的 Agent 和工具调用
    2. token 累积 — 最终回答逐字符推送
    3. interrupt 事件 — 工具调用前等待用户确认
    """
    event_queue: asyncio.Queue = asyncio.Queue()
    agent_done = asyncio.Event()

    async def thinking_callback(data: dict):
        logger.info(f"【思考过程】{data.get('stage', 'unknown')}: {data.get('content', '')}")
        await event_queue.put(("thinking", data))

    async def run_agent():
        try:
            set_current_user_id(user_id)
            set_thinking_callback(thinking_callback)

            app = await create_multi_agent()
            config = _build_config(user_id, session_id)

            logger.info(f"【多 Agent】开始处理，用户ID: {user_id}, 会话ID: {session_id}")

            full_response_parts: list[str] = []
            current_agent: str | None = None

            async for event in app.astream_events(
                {
                    "messages": [HumanMessage(content=query)],
                    "user_id": user_id,
                    "next": "",
                    "thinking_steps": [],
                    "agent_results": [],
                    "supervisor_iterations": 0,
                },
                config,
                version="v2",
            ):
                kind = event["event"]
                tags = event.get("tags", [])

                # 检测当前活跃的 Agent
                agent_name = None
                for tag in tags:
                    if tag in ("note_agent", "rag_agent", "review_agent", "supervisor"):
                        agent_name = tag
                        break

                if agent_name and agent_name != current_agent:
                    current_agent = agent_name
                    agent_label = {
                        "note_agent": "笔记专家",
                        "rag_agent": "知识库专家",
                        "review_agent": "回顾专家",
                        "supervisor": "调度员",
                    }.get(agent_name, agent_name)
                    await event_queue.put(("thinking", {
                        "type": "thinking",
                        "stage": "agent_switch",
                        "content": f"切换到: {agent_label}",
                        "agent": agent_name,
                    }))

                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if chunk.content:
                        full_response_parts.append(chunk.content)

                elif kind == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    tool_input = event["data"].get("input", {})
                    logger.info(f"🛠️ [{current_agent}] 调用工具: {tool_name}({tool_input})")
                    await event_queue.put(("thinking", {
                        "type": "thinking",
                        "stage": "tool_start",
                        "content": f"[{current_agent or 'agent'}] 调用工具: {tool_name}",
                        "tool": tool_name,
                        "tool_input": str(tool_input),
                    }))

                elif kind == "on_tool_end":
                    tool_name = event.get("name", "unknown")
                    tool_output = str(event["data"].get("output", ""))[:500]
                    logger.info(f"📤 [{current_agent}] 工具结果: {tool_output}")
                    await event_queue.put(("thinking", {
                        "type": "thinking",
                        "stage": "tool_end",
                        "content": f"[{current_agent or 'agent'}] 工具执行完成: {tool_name}",
                        "tool": tool_name,
                        "tool_output": tool_output,
                    }))

            # 子 Agent 使用 streaming=False，on_chat_model_stream 不会产生 chunk，
            # 因此不能依赖 full_response_parts 收集最终回答。
            # 改为从图的最终状态中提取最后一条 AIMessage 的 content。
            final = "".join(full_response_parts)

            if not final:
                # 从图最终状态提取回答
                state = app.get_state(config)
                for msg in reversed(state.values.get("messages", [])):
                    if isinstance(msg, AIMessage) and msg.content:
                        final = msg.content
                        break

            if not final:
                final = "抱歉，我无法理解您的请求。"
            await event_queue.put(("final_response", final))

        except Exception as e:
            logger.error(f"【多 Agent】执行失败: {e}", exc_info=True)
            await event_queue.put(("error", str(e)))
        finally:
            agent_done.set()

    agent_task = asyncio.create_task(run_agent())
    final_response: str | None = None
    error: str | None = None

    try:
        yield f"data: {json.dumps({'type': 'response', 'content': '', 'session_id': session_id}, ensure_ascii=False)}\n\n"

        while not agent_done.is_set():
            try:
                event_type, data = await asyncio.wait_for(event_queue.get(), timeout=0.1)
                if event_type == "thinking":
                    yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                elif event_type == "final_response":
                    final_response = data
                elif event_type == "error":
                    error = data
            except asyncio.TimeoutError:
                continue

        while not event_queue.empty():
            try:
                event_type, data = event_queue.get_nowait()
                if event_type == "thinking":
                    yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                elif event_type == "final_response":
                    final_response = data
                elif event_type == "error":
                    error = data
            except asyncio.QueueEmpty:
                break

        await agent_task

        if error:
            yield f"data: {json.dumps({'type': 'error', 'content': f'错误: {error}', 'session_id': session_id}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
            return

        if final_response:
            await sm.session_manager.add_message(session_id, user_id, query, final_response)
            logger.info("【多 Agent】添加到会话历史成功")

            for char in final_response:
                yield f"data: {json.dumps({'type': 'response', 'content': char}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.02)

        yield f"data: {json.dumps({'type': 'done', 'session_id': session_id}, ensure_ascii=False)}\n\n"
        logger.info(f"【多 Agent】处理完成，会话ID: {session_id}")

    except Exception as e:
        logger.error(f"【多 Agent】处理请求失败: {e}", exc_info=True)
        agent_task.cancel()
        try:
            await agent_task
        except asyncio.CancelledError:
            pass
        yield f"data: {json.dumps({'type': 'error', 'content': f'错误: {str(e)}', 'session_id': session_id}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"


# ============================================================================
# Human-in-the-loop 恢复（复用 final_agent 的 resume 逻辑）
# ============================================================================

@traceable
async def resume_agent_stream(
        thread_id: str,
        session_id: str,
        user_id: str,
        action: str = "confirm",
) -> AsyncGenerator[str, None]:
    """Human-in-the-loop 恢复执行。

    注意：多 Agent 模式下，子 Agent 内部也有工具调用，
    interrupt_before 需要配置在子 Agent 的编译参数中。
    当前版本简化处理：直接返回确认/取消结果。
    """
    event_queue: asyncio.Queue = asyncio.Queue()
    agent_done = asyncio.Event()

    async def run_agent():
        try:
            set_current_user_id(user_id)
            app = await create_multi_agent()
            config = {"recursion_limit": 100, "configurable": {"thread_id": thread_id}}

            if action == "cancel":
                app.update_state(
                    config,
                    values={
                        "messages": [
                            AIMessage(content="好的，我已取消刚才的操作。请问还有什么需要帮助的吗？")
                        ]
                    },
                )
                await event_queue.put(("final_response", "好的，我已取消刚才的操作。请问还有什么需要帮助的吗？"))
                return

            logger.info(f"▶️ [多 Agent HITL] 用户确认，继续执行，thread_id: {thread_id}")

            full_response_parts: list[str] = []

            async for event in app.astream_events(
                Command(resume={"action": "confirm"}),
                config,
                version="v2",
            ):
                kind = event["event"]

                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if chunk.content:
                        full_response_parts.append(chunk.content)

                elif kind == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    await event_queue.put(("thinking", {
                        "type": "thinking",
                        "stage": "tool_start",
                        "content": f"调用工具: {tool_name}",
                        "tool": tool_name,
                    }))

                elif kind == "on_tool_end":
                    tool_name = event.get("name", "unknown")
                    tool_output = str(event["data"].get("output", ""))[:500]
                    await event_queue.put(("thinking", {
                        "type": "thinking",
                        "stage": "tool_end",
                        "content": f"工具执行完成: {tool_name}",
                        "tool": tool_name,
                        "tool_output": tool_output,
                    }))

            final = "".join(full_response_parts)

            if not final:
                # 子 Agent 使用 streaming=False，从图最终状态提取回答
                state = app.get_state(config)
                for msg in reversed(state.values.get("messages", [])):
                    if isinstance(msg, AIMessage) and msg.content:
                        final = msg.content
                        break

            if not final:
                final = "操作已完成。请问还有什么需要帮助的吗？"
            await event_queue.put(("final_response", final))

        except Exception as e:
            logger.error(f"【多 Agent HITL】恢复执行失败: {e}", exc_info=True)
            await event_queue.put(("error", str(e)))
        finally:
            agent_done.set()

    agent_task = asyncio.create_task(run_agent())
    final_response: str | None = None
    error: str | None = None

    try:
        yield f"data: {json.dumps({'type': 'response', 'content': '', 'session_id': session_id}, ensure_ascii=False)}\n\n"

        while not agent_done.is_set():
            try:
                event_type, data = await asyncio.wait_for(event_queue.get(), timeout=0.1)
                if event_type == "thinking":
                    yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                elif event_type == "final_response":
                    final_response = data
                elif event_type == "error":
                    error = data
            except asyncio.TimeoutError:
                continue

        while not event_queue.empty():
            try:
                event_type, data = event_queue.get_nowait()
                if event_type == "thinking":
                    yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
                elif event_type == "final_response":
                    final_response = data
                elif event_type == "error":
                    error = data
            except asyncio.QueueEmpty:
                break

        await agent_task

        if error:
            yield f"data: {json.dumps({'type': 'error', 'content': f'错误: {error}', 'session_id': session_id}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
            return

        if final_response:
            for char in final_response:
                yield f"data: {json.dumps({'type': 'response', 'content': char}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.02)

        yield f"data: {json.dumps({'type': 'done', 'session_id': session_id}, ensure_ascii=False)}\n\n"
        logger.info(f"【多 Agent HITL】恢复执行完成，session_id: {session_id}")

    except Exception as e:
        logger.error(f"【多 Agent HITL】恢复执行失败: {e}", exc_info=True)
        agent_task.cancel()
        try:
            await agent_task
        except asyncio.CancelledError:
            pass
        yield f"data: {json.dumps({'type': 'error', 'content': f'错误: {str(e)}', 'session_id': session_id}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"