# MCP 学习指南 — 基于 MindNote 项目

> 本文档基于项目实际代码，将现有的 LangChain @tool 工具逐步迁移到 MCP 架构。

## 目录

1. [概念理解：MCP vs 你现在的工具](#1-概念理解)
2. [环境准备](#2-环境准备)
3. [阶段 1：创建第一个 MCP Server（入门）](#3-阶段-1入门)
4. [阶段 2：在 Agent 中接入 MCP Server](#4-阶段-2入门)
5. [阶段 3：迁移带数据库依赖的工具（进阶）](#5-阶段-3进阶)
6. [阶段 4：迁移 RAG 工具（进阶）](#6-阶段-4进阶)
7. [阶段 5：使用社区 MCP Server（高级）](#7-阶段-5高级)
8. [阶段 6：MCP Server 独立部署（高级）](#8-阶段-6高级)
9. [调试技巧](#9-调试技巧)
10. [MCP + LangGraph 结合](#10-mcp--langgraph-结合)

---

## 1. 概念理解

### 你现在的工具架构

```
文件：backend/app/agent/agent_tools.py

@tool(description="语义搜索用户的笔记...")
async def search_notes_tool(query: str, top_k: int = 5) -> str:
    user_id = get_current_user_id_from_context()    # ContextVar 获取用户ID
    async with AsyncSessionLocal() as db:            # 直接访问数据库
        results = await note_service.search_notes(...)
    return format_results(results)
```

**特点**：
- 工具是 Python 函数，和 Agent 在同一个进程
- 通过 `ContextVar` 传递 `user_id`（隐式传参）
- 直接访问数据库、Redis、ChromaDB

### MCP 架构

```
Agent（MCP Client）
  ↓ JSON-RPC over stdio
MCP Server（独立进程）
  ├── 工具1: what_time_is_now
  ├── 工具2: search_notes
  └── 工具3: create_note
```

**MCP Server 是独立进程**，通过标准协议（JSON-RPC）和 Agent 通信。

### 核心概念对照表

| LangChain @tool | MCP | 说明 |
|----------------|-----|------|
| `@tool` 装饰器 | `@mcp.tool()` 装饰器 | 工具定义方式 |
| Python 函数 | MCP Server 方法 | 工具实现位置 |
| 进程内直接调用 | JSON-RPC over stdio/SSE | 通信协议 |
| `ContextVar` 隐式传参 | 工具参数显式传递 | 参数传递方式 |
| 和 Agent 同进程 | 独立进程 | 部署方式 |
| 只能用 Python | 任何语言 | 技术栈限制 |

### MCP 三大资源类型

| 类型 | 说明 | 你的项目对应 |
|------|------|------------|
| **Tools** | 可执行的函数 | `search_notes`, `create_note` 等 |
| **Resources** | 只读数据源（文件、数据库记录） | 笔记内容、知识库文档 |
| **Prompts** | 预定义的提示词模板 | `main_prompt.txt`, `rag_summary_prompt.txt` |

---

## 2. 环境准备

### 安装依赖

```bash
cd backend
pip install mcp langchain-mcp-adapters
```

### 验证安装

```python
python -c "import mcp; print(mcp.__version__)"
python -c "from langchain_mcp_adapters.client import MultiServerMCPClient; print('OK')"
```

### 项目结构规划

```
backend/
├── mcp_servers/                    ← 新建：MCP Server 目录
│   ├── __init__.py
│   ├── time_server.py              ← 阶段 1：时间工具
│   ├── note_server.py              ← 阶段 3：笔记工具
│   ├── rag_server.py               ← 阶段 4：RAG 工具
│   └── review_server.py            ← 阶段 3：回顾工具
├── app/
│   ├── agent/
│   │   ├── agent.py                ← 现有代码（保留）
│   │   ├── agent_mcp.py            ← 新建：MCP 版 Agent
│   │   └── agent_tools.py          ← 现有工具（逐步迁移）
│   └── ...
```

---

## 3. 阶段 1：入门

> **目标**：把最简单的 `what_time_is_now` 工具改造成 MCP Server
> **新建文件**：`mcp_servers/time_server.py`
> **学习概念**：FastMCP、@mcp.tool()、stdio 传输

### 3.1 现有代码（对照）

```python
# agent_tools.py 现有方式
@tool(description="用于获取当前年月日时分的工具")
async def what_time_is_now() -> str:
    return f"当前时间是：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"
```

### 3.2 MCP Server 版本

```python
# mcp_servers/time_server.py
"""
阶段 1：时间工具 MCP Server
这是最简单的 MCP Server，没有外部依赖
"""

import datetime
from mcp.server.fastmcp import FastMCP

# 创建 MCP Server 实例
mcp = FastMCP("time-server")


@mcp.tool()
def what_time_is_now() -> str:
    """获取当前年月日时分"""
    return f"当前时间是：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"


if __name__ == "__main__":
    # 以 stdio 模式运行（Agent 通过子进程方式启动并通信）
    mcp.run(transport="stdio")
```

### 3.3 运行和测试

#### 方式 1：直接运行（测试 Server 是否正常）

```bash
cd backend
python mcp_servers/time_server.py
# 没有输出是正常的，Server 在等待 stdio 输入
# Ctrl+C 退出
```

#### 方式 2：用 MCP Inspector 调试（推荐）

```bash
# 安装 MCP Inspector（Node.js 工具）
npx @modelcontextprotocol/inspector python mcp_servers/time_server.py
```

会打开一个 Web 界面（默认 http://localhost:5173），可以：
- 查看所有注册的工具
- 手动调用工具测试
- 查看请求/响应的 JSON-RPC 消息

#### 方式 3：Python 脚本测试

```python
# test_mcp_time.py
"""测试 MCP Time Server"""
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test():
    # 配置 MCP Server 连接参数
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_servers/time_server.py"],
    )

    # 连接 Server
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 列出所有工具
            tools = await session.list_tools()
            print("可用工具:", [t.name for t in tools.tools])

            # 调用工具
            result = await session.call_tool("what_time_is_now", {})
            print("结果:", result.content[0].text)

asyncio.run(test())
```

### 3.4 关键概念

#### stdio 传输

```
Agent 进程
  ├── 启动子进程: python mcp_servers/time_server.py
  ├── 通过 stdin 发送 JSON-RPC 请求
  └── 通过 stdout 接收 JSON-RPC 响应

通信格式（JSON-RPC 2.0）：
  → {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "what_time_is_now", "arguments": {}}, "id": 1}
  ← {"jsonrpc": "2.0", "result": {"content": [{"type": "text", "text": "当前时间是：2025-01-15 14:30"}]}, "id": 1}
```

#### FastMCP vs 原始 MCP

```python
# FastMCP（推荐，类似 FastAPI 的开发体验）
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("my-server")

@mcp.tool()
def my_tool(param: str) -> str:
    """工具描述"""
    return result

# 原始 MCP（底层 API，需要手动处理 JSON-RPC）
from mcp import Server
server = Server("my-server")

@server.list_tools()
async def list_tools():
    return [Tool(name="my_tool", ...)]

@server.call_tool()
async def call_tool(name, arguments):
    if name == "my_tool":
        return result
```

### 3.5 练习任务

1. 运行 `time_server.py`，用 MCP Inspector 查看工具
2. 运行 `test_mcp_time.py`，验证工具调用
3. 添加一个新工具 `what_date_is_today`，返回当前日期
4. 修改工具返回格式，返回 JSON 而非字符串

---

## 4. 阶段 2：入门

> **目标**：在 Agent 中接入 MCP Server，混合使用 @tool 和 MCP 工具
> **新建文件**：`app/agent/agent_mcp.py`
> **学习概念**：MultiServerMCPClient、工具适配

### 4.1 接入 MCP Server

```python
# app/agent/agent_mcp.py
"""
阶段 2：在 Agent 中接入 MCP Server
LangChain @tool 工具和 MCP 工具混合使用
"""

import asyncio
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.agent.agent import AgentFactory
from app.agent.agent_tools import (
    create_note_tool,
    get_note_stats_tool,
    get_related_notes_tool,
    get_today_reviews_tool,
    get_user_info_tools,
    mark_reviewed_tool,
    rag_summary_tools,
    search_notes_tool,
    # 注意：what_time_is_now 已迁移到 MCP，这里不再导入
)
from app.core.logger_handler import logger
from app.utils.prompt_loader import load_prompt


async def create_agent_with_mcp():
    """
    创建混合工具 Agent：
    - 时间工具 → MCP Server（远程）
    - 其他工具 → LangChain @tool（本地）
    """
    # ===== 第 1 步：连接 MCP Server，获取 MCP 工具 =====
    mcp_client = MultiServerMCPClient({
        "time-server": {
            "command": "python",
            "args": ["mcp_servers/time_server.py"],
            "transport": "stdio",
        }
    })

    # 获取 MCP 工具（返回的是 LangChain BaseTool 格式）
    mcp_tools = await mcp_client.get_tools()
    logger.info(f"MCP 工具: {[t.name for t in mcp_tools]}")

    # ===== 第 2 步：准备本地 LangChain 工具 =====
    local_tools = [
        rag_summary_tools,
        get_user_info_tools,
        search_notes_tool,
        get_note_stats_tool,
        get_today_reviews_tool,
        mark_reviewed_tool,
        create_note_tool,
        get_related_notes_tool,
    ]

    # ===== 第 3 步：合并工具列表 =====
    all_tools = local_tools + mcp_tools
    logger.info(f"总工具数: {len(all_tools)}（本地 {len(local_tools)} + MCP {len(mcp_tools)}）")

    # ===== 第 4 步：创建 Agent（复用现有工厂） =====
    agent_factory = AgentFactory()
    executor = agent_factory.create_agent_executor(custom_tools=all_tools)

    return executor, mcp_client


# ===== 使用示例 =====

async def mcp_agent_demo():
    """演示 MCP Agent"""
    executor, mcp_client = await create_agent_with_mcp()

    try:
        # Agent 可以同时调用本地工具和 MCP 工具
        result = await executor.ainvoke({
            "input": "现在几点了？",
            "chat_history": [],
            "system_prompt": load_prompt('main_prompt'),
        })
        print(result["output"])
        # → Agent 调用 MCP 的 what_time_is_now 工具
    finally:
        # 清理 MCP 连接
        await mcp_client.close()


if __name__ == "__main__":
    asyncio.run(mcp_agent_demo())
```

### 4.2 工具调用流程对比

```
本地 @tool 工具：
  Agent → 直接调用 Python 函数 → 返回结果

MCP 工具：
  Agent → MultiServerMCPClient → 启动/连接 MCP Server 子进程
       → 发送 JSON-RPC 请求 → MCP Server 执行工具
       → 接收 JSON-RPC 响应 → 返回结果给 Agent
```

**对 Agent 来说，两种工具的使用方式完全一样**。`langchain-mcp-adapters` 会把 MCP 工具包装成 `BaseTool` 格式，Agent 感知不到差异。

### 4.3 练习任务

1. 运行 `mcp_agent_demo()`，验证 Agent 能调用 MCP 时间工具
2. 对比调用本地工具和 MCP 工具的耗时差异
3. 同时启动两个 MCP Server（time-server + 另一个自建的），验证 `MultiServerMCPClient` 的多服务器支持

---

## 5. 阶段 3：进阶

> **目标**：迁移带数据库依赖的工具（笔记搜索、回顾管理）
> **新建文件**：`mcp_servers/note_server.py`、`mcp_servers/review_server.py`
> **学习概念**：MCP Server 中的数据库访问、用户上下文传递

### 5.1 核心挑战：用户身份传递

现有方式用 `ContextVar` 隐式传递 `user_id`，但 MCP Server 是独立进程，`ContextVar` 无法跨进程。

**解决方案**：把 `user_id` 作为工具参数显式传递。

```python
# 现有方式（进程内，ContextVar 隐式传递）
@tool(description="搜索笔记")
async def search_notes_tool(query: str, top_k: int = 5) -> str:
    user_id = get_current_user_id_from_context()  # ← 隐式获取
    ...

# MCP 方式（跨进程，显式传递）
@mcp.tool()
async def search_notes(query: str, user_id: str, top_k: int = 5) -> str:
    #                                  ^^^^^^^^^^^^ 显式参数
    ...
```

### 5.2 笔记 MCP Server

```python
# mcp_servers/note_server.py
"""
阶段 3：笔记工具 MCP Server
迁移 search_notes, get_note_stats, create_note, get_related_notes
"""

import sys
import os
from mcp.server.fastmcp import FastMCP

# 把 backend 目录加入 path（MCP Server 是独立进程，需要手动配置）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.db_config import AsyncSessionLocal
from app.core.background_init import init_manager
from app.schemas.models import NoteCreate

mcp = FastMCP("note-server")


@mcp.tool()
async def search_notes(query: str, user_id: str, top_k: int = 5) -> str:
    """语义搜索用户的笔记。

    Args:
        query: 搜索关键词
        user_id: 用户ID
        top_k: 返回结果数量（默认5）
    """
    async with AsyncSessionLocal() as db:
        try:
            results = await init_manager.note_service.search_notes(
                db, user_id, query, top_k=top_k
            )
            if not results:
                return "未找到相关笔记"
            lines = [f"找到 {len(results)} 篇相关笔记：\n"]
            for i, note in enumerate(results, 1):
                lines.append(f"{i}. **{note.title}**")
                if note.category:
                    lines.append(f"   分类: {note.category}")
                if note.tags:
                    lines.append(f"   标签: {', '.join(note.tags)}")
                lines.append(f"   内容预览: {note.content[:200]}...\n")
            return "\n".join(lines)
        except Exception as e:
            return f"搜索笔记时出错: {str(e)}"


@mcp.tool()
async def get_note_stats(user_id: str) -> str:
    """获取用户的笔记统计信息。

    Args:
        user_id: 用户ID
    """
    async with AsyncSessionLocal() as db:
        try:
            stats = await init_manager.note_service.get_category_stats(db, user_id)
            lines = ["笔记统计\n"]
            lines.append(f"总笔记数: {stats['total']}\n")
            lines.append("各分类:")
            for cat in stats['categories']:
                lines.append(f"  {cat['category']}: {cat['count']} 篇")
            if stats['uncategorized'] > 0:
                lines.append(f"  未分类: {stats['uncategorized']} 篇")
            return "\n".join(lines)
        except Exception as e:
            return f"获取笔记统计时出错: {str(e)}"


@mcp.tool()
async def create_note(title: str, user_id: str, content: str = "") -> str:
    """创建一篇新笔记。

    Args:
        title: 笔记标题
        user_id: 用户ID
        content: 笔记内容（支持Markdown，可选）
    """
    async with AsyncSessionLocal() as db:
        try:
            payload = NoteCreate(title=title, content=content)
            note = await init_manager.note_service.create_note(db, user_id, payload)
            return f"笔记创建成功！\n- 标题: {note.title}\n- ID: {note.id}"
        except Exception as e:
            return f"创建笔记时出错: {str(e)}"


@mcp.tool()
async def get_related_notes(note_id: str, user_id: str, top_k: int = 3) -> str:
    """获取某篇笔记的关联推荐。

    Args:
        note_id: 笔记ID
        user_id: 用户ID
        top_k: 返回数量（默认3）
    """
    async with AsyncSessionLocal() as db:
        try:
            related = await init_manager.note_service.get_related_notes(
                db, note_id, user_id, top_k=top_k
            )
            if not related:
                return "未找到关联笔记"
            lines = [f"关联推荐（共 {len(related)} 项）\n"]
            for i, item in enumerate(related, 1):
                source_label = "笔记" if item['source'] == 'note' else "知识库"
                lines.append(f"{i}. [{source_label}] {item['title']}")
                lines.append(f"   相似度: {item['similarity']}")
            return "\n".join(lines)
        except Exception as e:
            return f"获取关联推荐时出错: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

### 5.3 回顾 MCP Server

```python
# mcp_servers/review_server.py
"""
阶段 3：回顾工具 MCP Server
迁移 get_today_reviews, mark_reviewed
"""

import sys
import os
from mcp.server.fastmcp import FastMCP

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.db_config import AsyncSessionLocal
from app.services.review_service import review_service

mcp = FastMCP("review-server")


@mcp.tool()
async def get_today_reviews(user_id: str) -> str:
    """获取今日待回顾的笔记列表。

    Args:
        user_id: 用户ID
    """
    async with AsyncSessionLocal() as db:
        try:
            reviews = await review_service.get_today_reviews(db, user_id)
            if not reviews:
                return "今日没有待回顾的笔记，继续保持！"
            lines = [f"今日待回顾笔记（共 {len(reviews)} 篇）\n"]
            for i, rv in enumerate(reviews, 1):
                lines.append(f"{i}. **{rv['title']}**")
                lines.append(f"   回顾次数: 第 {rv['review_count'] + 1} 次")
                lines.append(f"   内容预览: {rv['content_preview'][:100]}...\n")
            return "\n".join(lines)
        except Exception as e:
            return f"获取今日回顾时出错: {str(e)}"


@mcp.tool()
async def mark_reviewed(note_id: str, user_id: str) -> str:
    """标记一篇笔记为已回顾。

    Args:
        note_id: 笔记ID
        user_id: 用户ID
    """
    async with AsyncSessionLocal() as db:
        try:
            result = await review_service.mark_reviewed(db, note_id, user_id)
            if result["success"]:
                return f"已标记回顾完成！第 {result['review_count']} 次，下次间隔 {result['interval_days']} 天。"
            else:
                return f"标记失败: {result['message']}"
        except Exception as e:
            return f"标记回顾时出错: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

### 5.4 更新 Agent 接入多个 MCP Server

```python
# app/agent/agent_mcp.py（更新版）
async def create_agent_with_mcp():
    """接入 3 个 MCP Server + 本地 RAG 工具"""
    mcp_client = MultiServerMCPClient({
        "time-server": {
            "command": "python",
            "args": ["mcp_servers/time_server.py"],
            "transport": "stdio",
        },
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
    })

    mcp_tools = await mcp_client.get_tools()

    # RAG 工具暂时保留在本地（阶段 4 再迁移）
    local_tools = [
        rag_summary_tools,
        get_user_info_tools,
    ]

    all_tools = local_tools + mcp_tools

    agent_factory = AgentFactory()
    executor = agent_factory.create_agent_executor(custom_tools=all_tools)

    return executor, mcp_client
```

### 5.5 练习任务

1. 用 MCP Inspector 测试 `note_server` 的所有工具
2. 在 Agent 中测试"搜索笔记"功能，验证 MCP 工具正常工作
3. 给 `create_note` 工具增加参数校验（标题不能为空、长度限制）
4. 测试同时启动 3 个 MCP Server 的内存占用

---

## 6. 阶段 4：进阶

> **目标**：迁移 RAG 工具到 MCP Server
> **新建文件**：`mcp_servers/rag_server.py`
> **学习概念**：复杂依赖的 MCP Server、模型服务初始化

### 6.1 RAG MCP Server

```python
# mcp_servers/rag_server.py
"""
阶段 4：RAG 工具 MCP Server
迁移 rag_summary_tools
这是最复杂的工具，依赖向量数据库、BM25、重排序、LLM
"""

import sys
import os
from mcp.server.fastmcp import FastMCP

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.rag.rag_service import RagService

mcp = FastMCP("rag-server")


@mcp.tool()
async def rag_summary(query: str, user_id: str) -> str:
    """从向量数据库检索文档并生成摘要。

    Args:
        query: 查询内容
        user_id: 用户ID
    """
    try:
        # 每次调用创建新的 RagService 实例
        rag_service = RagService(user_id)
        result = await rag_service.get_documents_and_summary(query)

        documents = result.get("documents", [])
        summary = result.get("summary", "")

        formatted = f"摘要: {summary}\n\n检索到的文档列表:\n"
        for i, doc in enumerate(documents, 1):
            formatted += f"{i}. {doc}\n"

        return formatted
    except Exception as e:
        return f"RAG 检索时出错: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

### 6.2 最终的纯 MCP Agent

```python
# app/agent/agent_mcp.py（最终版）
"""
所有工具都迁移到 MCP 后的 Agent
本地不再有任何 @tool 工具
"""

async def create_full_mcp_agent():
    """所有工具都通过 MCP Server 提供"""
    mcp_client = MultiServerMCPClient({
        "time-server": {
            "command": "python",
            "args": ["mcp_servers/time_server.py"],
            "transport": "stdio",
        },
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

    mcp_tools = await mcp_client.get_tools()

    # get_user_info_tools 保留在本地（需要 JWT token，不适合跨进程）
    local_tools = [get_user_info_tools]

    all_tools = local_tools + mcp_tools

    agent_factory = AgentFactory()
    executor = agent_factory.create_agent_executor(custom_tools=all_tools)

    return executor, mcp_client
```

### 6.3 迁移完成后的工具分布

| 工具 | 位置 | 说明 |
|------|------|------|
| `what_time_is_now` | time-server | 纯函数，最简单 |
| `search_notes` | note-server | 数据库依赖 |
| `get_note_stats` | note-server | 数据库依赖 |
| `create_note` | note-server | 数据库 + 向量索引 |
| `get_related_notes` | note-server | 数据库 + ChromaDB |
| `get_today_reviews` | review-server | 数据库依赖 |
| `mark_reviewed` | review-server | 数据库依赖 |
| `rag_summary` | rag-server | 最复杂：向量+BM25+重排+LLM |
| `get_user_info` | 本地 @tool | 需要 JWT token，不适合跨进程 |

### 6.4 练习任务

1. 测试 RAG MCP Server 的启动时间（模型加载较慢）
2. 对比本地 RAG 工具和 MCP RAG 工具的调用延迟
3. 考虑：RAG Server 是否应该预加载模型（而不是每次调用时加载）？

---

## 7. 阶段 5：高级

> **目标**：使用社区现成的 MCP Server
> **学习概念**：MCP 生态、跨语言工具

### 7.1 接入 GitHub MCP Server

```python
# app/agent/agent_mcp.py
async def create_agent_with_community_mcp():
    """接入社区 MCP Server"""
    mcp_client = MultiServerMCPClient({
        # 你自己的 MCP Server
        "time-server": {
            "command": "python",
            "args": ["mcp_servers/time_server.py"],
            "transport": "stdio",
        },

        # 社区：GitHub MCP Server（Node.js）
        "github": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-github"],
            "env": {
                "GITHUB_PERSONAL_ACCESS_TOKEN": os.getenv("GITHUB_TOKEN"),
            },
            "transport": "stdio",
        },

        # 社区：文件系统 MCP Server（Node.js）
        "filesystem": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/allowed/dir"],
            "transport": "stdio",
        },

        # 社区：SQLite MCP Server（Python）
        "sqlite": {
            "command": "python",
            "args": ["-m", "mcp_server_sqlite", "--db-path", "data/notes.db"],
            "transport": "stdio",
        },
    })

    mcp_tools = await mcp_client.get_tools()
    # 现在你的 Agent 可以：
    # - 搜索/创建笔记（你的 MCP Server）
    # - 查看 GitHub 仓库、Issue、PR（社区 MCP Server）
    # - 读写文件（社区 MCP Server）
    # - 查询 SQLite 数据库（社区 MCP Server）
```

### 7.2 常用社区 MCP Server

| Server | 安装方式 | 功能 |
|--------|---------|------|
| GitHub | `npx @modelcontextprotocol/server-github` | 仓库、Issue、PR 管理 |
| Filesystem | `npx @modelcontextprotocol/server-filesystem` | 文件读写 |
| SQLite | `pip install mcp-server-sqlite` | 数据库查询 |
| PostgreSQL | `npx @modelcontextprotocol/server-postgres` | PostgreSQL 查询 |
| Brave Search | `npx @modelcontextprotocol/server-brave-search` | 网页搜索 |
| Google Drive | `npx @modelcontextprotocol/server-google-drive` | Google Drive 文件 |
| Slack | `npx @modelcontextprotocol/server-slack` | Slack 消息 |
| Puppeteer | `npx @modelcontextprotocol/server-puppeteer` | 浏览器自动化 |

完整列表：https://github.com/modelcontextprotocol/servers

### 7.3 练习任务

1. 接入 Filesystem MCP Server，让 Agent 能读取项目文件
2. 接入 Brave Search MCP Server，让 Agent 能搜索网页
3. 思考：哪些社区 MCP Server 对你的知识管理项目有价值？

---

## 8. 阶段 6：高级

> **目标**：MCP Server 从 stdio 改为 SSE，独立部署
> **学习概念**：SSE 传输、远程 MCP Server、生产部署

### 8.1 为什么需要 SSE 传输

| 传输方式 | 适用场景 | 特点 |
|---------|---------|------|
| stdio | 开发、单机部署 | Agent 启动子进程，简单但无法跨机器 |
| SSE | 生产、分布式部署 | MCP Server 独立部署，Agent 通过 HTTP 连接 |

### 8.2 改造为 SSE Server

```python
# mcp_servers/note_server_sse.py
"""
阶段 6：SSE 模式的 MCP Server
独立部署，通过 HTTP 通信
"""

import os
import sys
from mcp.server.fastmcp import FastMCP

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.db_config import AsyncSessionLocal
from app.core.background_init import init_manager
from app.schemas.models import NoteCreate

mcp = FastMCP("note-server")


@mcp.tool()
async def search_notes(query: str, user_id: str, top_k: int = 5) -> str:
    """语义搜索用户的笔记"""
    async with AsyncSessionLocal() as db:
        results = await init_manager.note_service.search_notes(
            db, user_id, query, top_k=top_k
        )
        if not results:
            return "未找到相关笔记"
        return "\n".join(f"{i+1}. {n.title}" for i, n in enumerate(results))


if __name__ == "__main__":
    # 以 SSE 模式运行，监听 8100 端口
    mcp.run(transport="sse", host="0.0.0.0", port=8100)
```

### 8.3 Agent 连接 SSE Server

```python
# app/agent/agent_mcp.py（SSE 版本）
async def create_agent_with_sse_mcp():
    """连接远程 SSE MCP Server"""
    mcp_client = MultiServerMCPClient({
        "note-server": {
            "url": "http://localhost:8100/sse",
            "transport": "sse",
        },
        "rag-server": {
            "url": "http://localhost:8101/sse",
            "transport": "sse",
        },
    })

    mcp_tools = await mcp_client.get_tools()
    # ... 创建 Agent
```

### 8.4 Docker Compose 部署

```yaml
# docker-compose.yml（追加）
services:
  mcp-note-server:
    build: .
    command: python mcp_servers/note_server_sse.py
    ports:
      - "8100:8100"
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/notes
    depends_on:
      - db

  mcp-rag-server:
    build: .
    command: python mcp_servers/rag_server_sse.py
    ports:
      - "8101:8101"
    environment:
      - CHROMA_DB_PATH=/data/chroma
    depends_on:
      - db
```

### 8.5 练习任务

1. 把 `note_server` 改为 SSE 模式，独立启动
2. Agent 通过 HTTP 连接 SSE Server，验证工具调用
3. 用 Docker Compose 部署 MCP Server，验证跨容器通信

---

## 9. 调试技巧

### 9.1 MCP Inspector

```bash
# 调试 stdio Server
npx @modelcontextprotocol/inspector python mcp_servers/time_server.py

# 调试 SSE Server
npx @modelcontextprotocol/inspector http://localhost:8100/sse
```

Inspector 功能：
- 查看所有注册的工具、资源、提示词
- 手动调用工具测试
- 查看 JSON-RPC 请求/响应
- 查看工具 schema

### 9.2 日志调试

```python
# MCP Server 端加日志
import logging
logging.basicConfig(level=logging.DEBUG)

@mcp.tool()
async def search_notes(query: str, user_id: str) -> str:
    logging.info(f"search_notes called: query={query}, user_id={user_id}")
    # ...
    logging.info(f"search_notes result: {len(results)} items")
```

### 9.3 查看 MCP 通信内容

```python
# Agent 端打印 MCP 工具的 schema
mcp_tools = await mcp_client.get_tools()
for tool in mcp_tools:
    print(f"工具: {tool.name}")
    print(f"  描述: {tool.description}")
    print(f"  参数: {tool.args_schema.model_json_schema()}")
    print()
```

### 9.4 常见问题

| 问题 | 原因 | 解决 |
|------|------|------|
| MCP Server 启动失败 | `sys.path` 没配置 | 确保 `sys.path.insert(0, ...)` 正确 |
| 工具调用超时 | 数据库连接慢 | 增加 `mcp_client` 的超时配置 |
| 模型加载失败 | 环境变量未传入子进程 | 在 MCP Client 配置中设置 `env` |
| `user_id` 为空 | Agent 没传参 | 检查工具描述是否明确要求 `user_id` |

---

## 10. MCP + LangGraph 结合

> 完成 LangGraph 学习指南后再看本节

### 10.1 在 LangGraph 中使用 MCP 工具

```python
# LangGraph + MCP 完美结合
from langgraph.prebuilt import create_react_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

async def create_langgraph_mcp_agent():
    """LangGraph Agent + MCP 工具"""
    mcp_client = MultiServerMCPClient({
        "time-server": {
            "command": "python",
            "args": ["mcp_servers/time_server.py"],
            "transport": "stdio",
        },
        "note-server": {
            "command": "python",
            "args": ["mcp_servers/note_server.py"],
            "transport": "stdio",
        },
    })

    mcp_tools = await mcp_client.get_tools()

    # LangGraph 的 create_react_agent 直接使用 MCP 工具
    agent = create_react_agent(
        model=chat_model,
        tools=mcp_tools,           # ← MCP 工具
        checkpointer=MemorySaver(),
    )

    return agent, mcp_client


# 调用
agent, mcp_client = await create_langgraph_mcp_agent()
result = await agent.ainvoke(
    {"messages": [HumanMessage(content="搜索深度学习笔记")]},
    config={"configurable": {"thread_id": "user-123:session-abc"}},
)
```

### 10.2 架构对比

```
阶段 1（现在）：
  AgentExecutor + LangChain @tool（进程内）

阶段 2（学完 LangGraph）：
  LangGraph StateGraph + LangChain @tool（进程内）

阶段 3（学完 MCP）：
  LangGraph StateGraph + MCP Server（跨进程）

最终架构：
  LangGraph StateGraph
    ├── MCP time-server（stdio）
    ├── MCP note-server（SSE，独立部署）
    ├── MCP rag-server（SSE，独立部署）
    └── MCP github-server（社区，npx）
```

---

## 学习进度检查表

- [ ] 阶段 1：创建 time_server.py，用 MCP Inspector 测试
- [ ] 阶段 2：在 Agent 中接入 MCP Server，混合使用工具
- [ ] 阶段 3：迁移笔记工具和回顾工具到 MCP Server
- [ ] 阶段 4：迁移 RAG 工具到 MCP Server
- [ ] 阶段 5：接入至少一个社区 MCP Server
- [ ] 阶段 6：把 MCP Server 改为 SSE 模式，独立部署
- [ ] MCP + LangGraph 结合使用
- [ ] 理解 stdio vs SSE 传输的区别
- [ ] 能用 MCP Inspector 调试任何 MCP Server
