# LangGraph 瀛︿範鎸囧崡 鈥?鍩轰簬 MindNote 椤圭洰

> 鏈枃妗ｅ熀浜庨」鐩疄闄呬唬鐮侊紝姣忎釜闃舵閮芥湁瀵瑰簲鐨勬枃浠惰矾寰勫拰浠ｇ爜绀轰緥銆?
## 鐩綍

1. [姒傚康鐞嗚В锛歀angGraph vs 浣犵幇鍦ㄧ殑浠ｇ爜](#1-姒傚康鐞嗚В)
2. [鐜鍑嗗](#2-鐜鍑嗗)
3. [闃舵 1锛氱敤 create_react_agent 鏇挎崲 AgentExecutor锛堝叆闂級](#3-闃舵-1鍏ラ棬)
4. [闃舵 2锛氳嚜瀹氫箟 StateGraph锛堣繘闃讹級](#4-闃舵-2杩涢樁)
5. [闃舵 3锛歊AG 绠￠亾寤烘ā涓哄浘锛堣繘闃讹級](#5-闃舵-3杩涢樁)
6. [闃舵 4锛氬 Agent 鍗忎綔锛堥珮绾э級](#6-闃舵-4楂樼骇)
7. [闃舵 5锛欻uman-in-the-loop锛堥珮绾э級](#7-闃舵-5楂樼骇)
8. [闃舵 6锛欳heckpointer 鏇挎崲 session_manager锛堥珮绾э級](#8-闃舵-6楂樼骇)
9. [璋冭瘯鎶€宸(#9-璋冭瘯鎶€宸?

---

## 1. 姒傚康鐞嗚В

### 浣犵幇鍦ㄧ殑 Agent 鏋舵瀯

```
鏂囦欢锛歜ackend/app/agent/agent.py

鐢ㄦ埛鏌ヨ
  鈫?AgentFactory.create_agent_executor()
  鈹溾攢鈹€ create_tool_calling_agent(chat_model, tools, prompt)  鈫?LangChain 鏃ф柟寮?  鈹斺攢鈹€ AgentExecutor(agent=agent, tools=tools)               鈫?榛戠洅鎵ц鍣?  鈫?executor.astream({"input": query, "chat_history": history})
  鈫?杈撳嚭缁撴灉 + intermediate_steps
```

**闂**锛?- `AgentExecutor` 鏄粦鐩掞紝鏃犳硶鍦ㄥ伐鍏疯皟鐢ㄥ墠鍚庢彃鍏ヨ嚜瀹氫箟閫昏緫
- 浼氳瘽鍘嗗彶鎵嬪姩绠＄悊锛坄session_manager.get_history` / `add_message`锛?- 鎬濊€冭繃绋嬮€氳繃 `asyncio.Queue` + 鍥炶皟鍑芥暟妯℃嫙锛屽鏉備笖鑴嗗急

### LangGraph 鏋舵瀯

```
鐢ㄦ埛鏌ヨ
  鈫?StateGraph锛堜綘瀹氫箟鐨勫浘锛?  鈹溾攢鈹€ agent 鑺傜偣 鈫?LLM 鍐崇瓥锛堣皟鐢ㄥ伐鍏?or 鍥炵瓟锛?  鈹溾攢鈹€ tools 鑺傜偣 鈫?鎵ц宸ュ叿
  鈹斺攢鈹€ 鏉′欢杈?鈫?鏈?tool_calls 鍘?tools 鑺傜偣锛屾病鏈夊氨缁撴潫
  鈫?鑷姩绠＄悊浼氳瘽鐘舵€侊紙閫氳繃 checkpointer + thread_id锛?  鈫?杈撳嚭缁撴灉 + 姣忎竴姝ョ殑 state 蹇収
```

**浼樺娍**锛?- 鍥剧粨鏋勫彲瑙嗗寲锛屾瘡涓€姝ラ兘鍙帶銆佸彲璋冭瘯
- 鑺傜偣涔嬮棿鍙互鎻掑叆浠绘剰鑷畾涔夐€昏緫
- 鍐呯疆鐘舵€佹寔涔呭寲锛坈heckpointer锛夛紝涓嶉渶瑕佹墜鍐?session_manager
- 鍘熺敓鏀寔娴佸紡浜嬩欢銆乭uman-in-the-loop銆佸瓙鍥?
### 鏍稿績姒傚康瀵圭収琛?
| LangChain 鏃ф蹇?| LangGraph 鏂版蹇?| 璇存槑 |
|-----------------|-----------------|------|
| `AgentExecutor` | `StateGraph` | 缂栨帓瀹瑰櫒 |
| `agent` + `tools` | 鑺傜偣锛圢ode锛?| 鍥句腑鐨勫鐞嗗崟鍏?|
| 鎵ц娴佺▼鍥哄畾 | 杈癸紙Edge锛?| 鑺傜偣闂寸殑璺宠浆锛屾敮鎸佹潯浠惰矾鐢?|
| 鏃犵姸鎬?| `State`锛圱ypedDict锛?| 鍦ㄨ妭鐐归棿娴佸姩鐨勬暟鎹?|
| 鎵嬪姩绠＄悊 history | `Checkpointer` + `thread_id` | 鑷姩鎸佷箙鍖栦細璇濈姸鎬?|
| `intermediate_steps` | `state` 蹇収 | 姣忎竴姝ョ殑瀹屾暣鐘舵€?|
| `astream` | `astream_events` | 娴佸紡杈撳嚭锛屾敮鎸佷簨浠惰繃婊?|

---

## 2. 鐜鍑嗗

### 瀹夎渚濊禆

```bash
cd backend
pip install langgraph langgraph-checkpoint-redis
```

### 楠岃瘉瀹夎

```python
python -c "import langgraph; print(langgraph.__version__)"
```

### 椤圭洰缁撴瀯瑙勫垝

```
backend/
鈹溾攢鈹€ app/
鈹?  鈹溾攢鈹€ agent/
鈹?  鈹?  鈹溾攢鈹€ agent.py              鈫?鐜版湁浠ｇ爜锛堜繚鐣欙紝浣滀负瀵圭収锛?鈹?  鈹?  鈹溾攢鈹€ agent_langgraph.py    鈫?鏂板缓锛歀angGraph 鐗堟湰
鈹?  鈹?  鈹溾攢鈹€ agent_tools.py        鈫?宸ュ叿瀹氫箟锛堜袱涓増鏈叡鐢級
鈹?  鈹?  鈹斺攢鈹€ graph/
鈹?  鈹?      鈹溾攢鈹€ __init__.py
鈹?  鈹?      鈹溾攢鈹€ basic_agent.py    鈫?闃舵 1锛歝reate_react_agent
鈹?  鈹?      鈹溾攢鈹€ custom_agent.py   鈫?闃舵 2锛氳嚜瀹氫箟 StateGraph
鈹?  鈹?      鈹溾攢鈹€ rag_graph.py      鈫?闃舵 3锛歊AG 绠￠亾鍥?鈹?  鈹?      鈹斺攢鈹€ multi_agent.py    鈫?闃舵 4锛氬 Agent
鈹?  鈹斺攢鈹€ ...
```

---

## 3. 闃舵 1锛氬叆闂?
> **鐩爣**锛氱敤 `create_react_agent` 涓€琛屾浛鎹?`AgentExecutor`
> **鏀瑰姩鏂囦欢**锛氭柊寤?`agent/graph/basic_agent.py`
> **瀛︿範姒傚康**锛歋tateGraph銆乀oolNode銆乼hread_id

### 3.1 鐜版湁浠ｇ爜锛堝鐓э級

```python
# agent.py 鐜版湁鏂瑰紡
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent

agent = create_tool_calling_agent(chat_model, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools)

# 璋冪敤
result = await executor.ainvoke({
    "input": query,
    "chat_history": chat_history,
    "system_prompt": system_prompt
})
# result["output"] 鏄洖绛?```

### 3.2 LangGraph 鐗堟湰

```python
# agent/graph/basic_agent.py
"""
闃舵 1锛氱敤 LangGraph 鐨?create_react_agent 鏇挎崲 AgentExecutor
杩欐槸鏈€灏忔敼鍔ㄦ柟妗?鈥斺€?宸ュ叿銆佹ā鍨嬨€佹彁绀鸿瘝鍏ㄩ儴澶嶇敤
"""

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from app.agent.agent_tools import (
    create_note_tool,
    get_note_stats_tool,
    get_related_notes_tool,
    get_today_reviews_tool,
    get_user_info_tools,
    mark_reviewed_tool,
    rag_summary_tools,
    search_notes_tool,
    what_time_is_now,
)
from app.agent.agent import AgentFactory
from app.core.logger_handler import logger
from app.utils.prompt_loader import load_prompt


# 澶嶇敤鐜版湁鐨勬ā鍨嬪垱寤洪€昏緫
agent_factory = AgentFactory()
chat_model = agent_factory._create_chat_model()

# 澶嶇敤鐜版湁鐨勫伐鍏?tools = [
    rag_summary_tools,
    what_time_is_now,
    get_user_info_tools,
    search_notes_tool,
    get_note_stats_tool,
    get_today_reviews_tool,
    mark_reviewed_tool,
    create_note_tool,
    get_related_notes_tool,
]

# 澶嶇敤鐜版湁鐨勭郴缁熸彁绀鸿瘝
system_prompt = load_prompt('main_prompt')


def create_basic_agent():
    """
    鍒涘缓鍩虹 LangGraph Agent
    浣跨敤 MemorySaver 鍦ㄥ唴瀛樹腑淇濆瓨浼氳瘽鐘舵€侊紙閲嶅惎鍚庝涪澶憋級
    """
    return create_react_agent(
        model=chat_model,
        tools=tools,
        prompt=SystemMessage(content=system_prompt),
        checkpointer=MemorySaver(),
    )


# ===== 浣跨敤绀轰緥 =====

async def basic_agent_demo():
    """婕旂ず鍩烘湰璋冪敤"""
    agent = create_basic_agent()

    # 绗竴娆″璇?    result = await agent.ainvoke(
        {"messages": [HumanMessage(content="甯垜鎼滅储鍏充簬鏈哄櫒瀛︿範鐨勭瑪璁?)]},
        config={"configurable": {"thread_id": "user-123:session-abc"}},
    )
    # result["messages"][-1].content 鏄?AI 鐨勫洖绛?    print(result["messages"][-1].content)

    # 绗簩娆″璇濓紙鍚屼竴涓?thread_id锛岃嚜鍔ㄧ户鎵夸笂涓嬫枃锛?    result = await agent.ainvoke(
        {"messages": [HumanMessage(content="绗竴绡囩瑪璁扮殑璇︾粏鍐呭鏄粈涔堬紵")]},
        config={"configurable": {"thread_id": "user-123:session-abc"}},
    )
    # Agent 鑷姩璁板緱涓婁竴杞殑鎼滅储缁撴灉锛佷笉闇€瑕佹墜鍔ㄤ紶 chat_history
    print(result["messages"][-1].content)


async def basic_agent_stream_demo():
    """婕旂ず娴佸紡杈撳嚭"""
    agent = create_basic_agent()

    async for event in agent.astream_events(
        {"messages": [HumanMessage(content="鐜板湪鍑犵偣浜嗭紵")]},
        config={"configurable": {"thread_id": "demo-stream"}},
        version="v2",
    ):
        kind = event["event"]

        if kind == "on_chat_model_stream":
            # LLM 閫?token 杈撳嚭
            chunk = event["data"]["chunk"]
            if chunk.content:
                print(chunk.content, end="", flush=True)

        elif kind == "on_tool_start":
            # 宸ュ叿寮€濮嬫墽琛?            print(f"\n[宸ュ叿璋冪敤] {event['name']}")

        elif kind == "on_tool_end":
            # 宸ュ叿鎵ц瀹屾垚
            print(f"[宸ュ叿缁撴灉] {event['data'].get('output', '')[:100]}...")
```

### 3.3 鍏抽敭宸紓瀵规瘮

| 鏂归潰 | AgentExecutor锛堟棫锛?| create_react_agent锛堟柊锛?|
|------|--------------------|-----------------------|
| 浼氳瘽鍘嗗彶 | 鎵嬪姩浼犲叆 `chat_history` | 鑷姩閫氳繃 `thread_id` 绠＄悊 |
| 娴佸紡杈撳嚭 | `astream` + 鎵嬪姩瑙ｆ瀽 chunk | `astream_events` + 浜嬩欢绫诲瀷杩囨护 |
| 宸ュ叿璋冪敤杩囩▼ | `intermediate_steps` | `on_tool_start` / `on_tool_end` 浜嬩欢 |
| 鐘舵€佹寔涔呭寲 | 鎵嬪姩 `session_manager` | `checkpointer` 鑷姩澶勭悊 |
| 浠ｇ爜琛屾暟 | ~60 琛岋紙agent.py 宸ュ巶+璋冪敤锛?| ~10 琛?|

### 3.4 缁冧範浠诲姟

1. 杩愯 `basic_agent_demo()`锛岃瀵?Agent 濡備綍鑷姩璁颁綇涓婁笅鏂?2. 杩愯 `basic_agent_stream_demo()`锛岃瀵熷伐鍏疯皟鐢ㄤ簨浠舵祦
3. 淇敼 `thread_id` 涓轰笉鍚屽€硷紝楠岃瘉浼氳瘽闅旂
4. 鍦?LangSmith 涓煡鐪嬪浘缁撴瀯锛坄langgraph` 浼氳嚜鍔ㄤ笂鎶ワ級

---

## 4. 闃舵 2锛氳繘闃?
> **鐩爣**锛氫笉鐢?`create_react_agent`锛屾墜鍔ㄧ敤 `StateGraph` 鎼缓 Agent
> **鏀瑰姩鏂囦欢**锛氭柊寤?`agent/graph/custom_agent.py`
> **瀛︿範姒傚康**锛氳嚜瀹氫箟 State銆佽妭鐐瑰嚱鏁般€佹潯浠惰竟銆佽矾鐢卞嚱鏁?
### 4.1 瀹氫箟 State

```python
# agent/graph/custom_agent.py
"""
闃舵 2锛氳嚜瀹氫箟 StateGraph
鎵嬪姩瀹氫箟鐘舵€併€佽妭鐐广€佽竟 鈥斺€?鐞嗚В LangGraph 鐨勫簳灞傝繍浣?"""

from typing import Annotated, TypedDict
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.agent.agent import AgentFactory
from app.agent.agent_tools import (
    create_note_tool, get_note_stats_tool, get_related_notes_tool,
    get_today_reviews_tool, get_user_info_tools, mark_reviewed_tool,
    rag_summary_tools, search_notes_tool, what_time_is_now,
)
from app.utils.prompt_loader import load_prompt


# ===== 绗?1 姝ワ細瀹氫箟 State =====

class AgentState(TypedDict):
    """Agent 鐨勭姸鎬佸畾涔?
    add_messages 鏄竴涓?reducer 鍑芥暟锛?    - 褰撹妭鐐硅繑鍥?{"messages": [new_msg]} 鏃讹紝鑷姩杩藉姞鍒扮幇鏈夊垪琛?    - 鑰屼笉鏄鐩栨暣涓垪琛?    """
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: str                    # 褰撳墠鐢ㄦ埛 ID锛堣疮绌挎暣涓浘锛?    thinking_steps: list[dict]      # 鎬濊€冭繃绋嬭褰曪紙鑷畾涔夊瓧娈碉級


# ===== 绗?2 姝ワ細瀹氫箟鑺傜偣 =====

agent_factory = AgentFactory()
chat_model = agent_factory._create_chat_model()
system_prompt = load_prompt('main_prompt')

tools = [
    rag_summary_tools, what_time_is_now, get_user_info_tools,
    search_notes_tool, get_note_stats_tool, get_today_reviews_tool,
    mark_reviewed_tool, create_note_tool, get_related_notes_tool,
]

# 鎶婂伐鍏风粦瀹氬埌妯″瀷涓婏紙璁╂ā鍨嬬煡閬撴湁鍝簺宸ュ叿鍙敤锛?model_with_tools = chat_model.bind_tools(tools)


async def agent_node(state: AgentState) -> dict:
    """Agent 鑺傜偣锛歀LM 鍐冲畾涓嬩竴姝ュ仛浠€涔?
    杈撳叆锛氬綋鍓?state锛堝寘鍚墍鏈夋秷鎭巻鍙诧級
    杈撳嚭锛歿"messages": [ai_response], "thinking_steps": [...]}
    """
    messages = state["messages"]

    # 纭繚绯荤粺鎻愮ず璇嶅湪鏈€鍓嶉潰
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=system_prompt)] + messages

    # 璋冪敤 LLM
    response = await model_with_tools.ainvoke(messages)

    # 璁板綍鎬濊€冭繃绋?    thinking_steps = state.get("thinking_steps", [])
    if response.tool_calls:
        for tc in response.tool_calls:
            thinking_steps.append({
                "stage": "tool_call",
                "content": f"鍐冲畾璋冪敤宸ュ叿: {tc['name']}",
                "tool": tc["name"],
                "tool_input": tc["args"],
            })

    return {
        "messages": [response],
        "thinking_steps": thinking_steps,
    }


# ToolNode 鏄?LangGraph 棰勬瀯寤虹殑宸ュ叿鎵ц鑺傜偣
# 瀹冧細鑷姩璇诲彇鏈€鍚庝竴鏉℃秷鎭殑 tool_calls锛屾墽琛屽搴斿伐鍏凤紝杩斿洖 ToolMessage
tool_node = ToolNode(tools)


# ===== 绗?3 姝ワ細瀹氫箟鏉′欢杈癸紙璺敱鍑芥暟锛?====

def should_use_tools(state: AgentState) -> str:
    """璺敱鍑芥暟锛氬垽鏂槸缁х画璋冪敤宸ュ叿锛岃繕鏄粨鏉?
    杩斿洖鍊煎搴?add_conditional_edges 涓畾涔夌殑鐩爣鑺傜偣
    """
    last_message = state["messages"][-1]

    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"    # LLM 鎯宠皟鐢ㄥ伐鍏?鈫?鍘?tools 鑺傜偣
    else:
        return "end"      # LLM 鐩存帴鍥炵瓟浜?鈫?缁撴潫


# ===== 绗?4 姝ワ細缁勮鍥?=====

def create_custom_agent():
    """鍒涘缓鑷畾涔?Agent 鍥?""
    graph = StateGraph(AgentState)

    # 娣诲姞鑺傜偣
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    # 璁剧疆鍏ュ彛
    graph.set_entry_point("agent")

    # 娣诲姞杈?    # agent 鈫?鏉′欢璺敱锛坱ools 鎴?end锛?    graph.add_conditional_edges(
        "agent",
        should_use_tools,
        {"tools": "tools", "end": END},
    )

    # tools 鈫?agent锛堝伐鍏锋墽琛屽畬鍚庡洖鍒?agent 鍋氬喅绛栵級
    graph.add_edge("tools", "agent")

    # 缂栬瘧鍥?    from langgraph.checkpoint.memory import MemorySaver
    return graph.compile(checkpointer=MemorySaver())


# ===== 浣跨敤绀轰緥 =====

async def custom_agent_demo():
    """婕旂ず鑷畾涔?Agent"""
    agent = create_custom_agent()

    result = await agent.ainvoke(
        {
            "messages": [HumanMessage(content="甯垜鎼滅储鍏充簬娣卞害瀛︿範鐨勭瑪璁?)],
            "user_id": "user-123",
            "thinking_steps": [],
        },
        config={"configurable": {"thread_id": "custom-demo"}},
    )

    # 鏌ョ湅鏈€缁堝洖绛?    print("鍥炵瓟:", result["messages"][-1].content)

    # 鏌ョ湅鎬濊€冭繃绋嬶紙鑷畾涔?state 瀛楁锛?    print("\n鎬濊€冭繃绋?")
    for step in result["thinking_steps"]:
        print(f"  [{step['stage']}] {step['content']}")
```

### 4.2 鍥剧粨鏋勫彲瑙嗗寲

```
         鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?         鈹? START  鈹?         鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹?              鈫?         鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?         鈹? agent  鈹?鈫?LLM 鍐崇瓥鑺傜偣
         鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹?              鈫?        should_use_tools?
         鈹屸攢鈹€鈹€鈹€鈹粹攢鈹€鈹€鈹€鈹?         鈫?        鈫?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? END
    鈹? tools  鈹?鈫?宸ュ叿鎵ц鑺傜偣
    鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹?         鈹?         鈹斺攢鈹€鈫?back to "agent"
```

### 4.3 缁冧範浠诲姟

1. 鍦?`agent_node` 鍜?`tools` 涔嬮棿鍔犱竴涓?`safety_check` 鑺傜偣锛屾鏌ュ伐鍏疯皟鐢ㄦ槸鍚﹀畨鍏?2. 淇敼 `AgentState`锛屽鍔?`tool_call_count` 瀛楁锛岄檺鍒舵渶澶氳皟鐢?5 娆″伐鍏?3. 鐢?`astream_events` 瑙傚療姣忎釜鑺傜偣鐨勪簨浠舵祦

---

## 5. 闃舵 3锛氳繘闃?
> **鐩爣**锛氭妸 RAG 绠￠亾寤烘ā涓?StateGraph
> **鏀瑰姩鏂囦欢**锛氭柊寤?`agent/graph/rag_graph.py`
> **瀛︿範姒傚康**锛氬苟琛岃妭鐐广€佺姸鎬佺疮绉€佹潯浠堕噸璇?
### 5.1 鐜版湁 RAG 娴佺▼

```
鏂囦欢锛歜ackend/app/rag/rag_service.py

褰撳墠娴佺▼锛堢嚎鎬э紝鏃犻噸璇曪級锛?  HyDE 鐢熸垚 鈫?鐭ヨ瘑搴撴绱?+ 绗旇妫€绱紙骞惰锛夆啋 閲嶆帓搴?鈫?LLM 鐢熸垚鎽樿
```

### 5.2 LangGraph 鐗堟湰锛堝甫鑷€傚簲閲嶈瘯锛?
```python
# agent/graph/rag_graph.py
"""
闃舵 3锛歊AG 绠￠亾寤烘ā涓?StateGraph
澧炲姞"妫€绱㈣川閲忎笉澶?鈫?閲嶅啓鏌ヨ 鈫?閲嶆柊妫€绱?鐨勮嚜閫傚簲寰幆
"""

import asyncio
from typing import TypedDict
from langchain_core.messages import HumanMessage
from langchain_core.prompts import PromptTemplate
from langgraph.graph import END, StateGraph

from app.core.background_init import init_manager
from app.rag.vector_store import VectorStoreService
from app.utils.prompt_loader import load_prompt


class RagState(TypedDict):
    query: str                   # 鍘熷鏌ヨ
    rewritten_query: str         # 閲嶅啓鍚庣殑鏌ヨ锛堥噸璇曟椂浣跨敤锛?    hyde_doc: str                # HyDE 鍋囪鏂囨。
    kb_results: list[str]        # 鐭ヨ瘑搴撴绱㈢粨鏋?    note_results: list[str]      # 绗旇妫€绱㈢粨鏋?    reranked: list[str]          # 閲嶆帓搴忓悗鐨勭粨鏋?    answer: str                  # 鏈€缁堝洖绛?    retry_count: int             # 閲嶈瘯娆℃暟
    user_id: str                 # 鐢ㄦ埛 ID


# ===== 鑺傜偣瀹氫箟 =====

hyde_prompt = PromptTemplate.from_template(
    "鍩轰簬浠ヤ笅闂锛岀敓鎴愪竴涓缁嗙殑鍋囪鎬у洖绛旓細\n\n闂锛歿query}\n\n鍋囪鎬у洖绛旓細"
)


async def hyde_node(state: RagState) -> dict:
    """鑺傜偣 1锛氱敓鎴?HyDE 鍋囪鏂囨。"""
    query = state.get("rewritten_query") or state["query"]
    chain = hyde_prompt | init_manager.chat_model
    response = await chain.ainvoke({"query": query})
    return {"hyde_doc": response.content, "rewritten_query": query}


async def retrieve_kb_node(state: RagState) -> dict:
    """鑺傜偣 2a锛氱煡璇嗗簱妫€绱?""
    vector_store = VectorStoreService()
    retriever = await vector_store.get_retriever(
        state["hyde_doc"], state["user_id"]
    )
    docs = await retriever.ainvoke(state["hyde_doc"])
    return {"kb_results": [doc.page_content for doc in docs]}


async def retrieve_notes_node(state: RagState) -> dict:
    """鑺傜偣 2b锛氱瑪璁版绱?""
    note_service = init_manager.note_service
    from app.db.db_config import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        results = await note_service.search_notes(
            db, state["user_id"], state["hyde_doc"], top_k=3
        )
    return {"note_results": [r.content[:500] for r in results]}


async def rerank_node(state: RagState) -> dict:
    """鑺傜偣 3锛氬悎骞?+ 閲嶆帓搴?""
    all_results = state["kb_results"] + state["note_results"]
    # 杩欓噷鍙互鎺ュ叆浣犵殑 reranker 鏈嶅姟
    # 绠€鍖栫増锛氭寜闀垮害鎺掑簭锛堝疄闄呯敤浣犵殑 reranker锛?    reranked = sorted(all_results, key=len, reverse=True)[:5]
    return {"reranked": reranked}


def should_retry(state: RagState) -> str:
    """鏉′欢杈癸細鍒ゆ柇妫€绱㈢粨鏋滄槸鍚﹁冻澶?""
    if len(state["reranked"]) < 3 and state.get("retry_count", 0) < 2:
        return "rewrite"     # 缁撴灉涓嶅锛岄噸鍐欐煡璇?    return "generate"        # 缁撴灉瓒冲锛岀敓鎴愬洖绛?

async def rewrite_query_node(state: RagState) -> dict:
    """鑺傜偣 4锛氶噸鍐欐煡璇紙閲嶈瘯鏃朵娇鐢級"""
    rewrite_prompt = PromptTemplate.from_template(
        "鍘熷鏌ヨ銆寋query}銆嶇殑妫€绱㈢粨鏋滀笉澶熷ソ銆?
        "璇锋崲涓€涓搴﹂噸鏂拌〃杩拌繖涓煡璇紝浣垮叾鏇村鏄撴绱㈠埌鐩稿叧鏂囨。銆俓n"
        "鏂版煡璇細"
    )
    chain = rewrite_prompt | init_manager.chat_model
    response = await chain.ainvoke({"query": state["query"]})
    return {
        "rewritten_query": response.content.strip(),
        "retry_count": state.get("retry_count", 0) + 1,
    }


async def generate_node(state: RagState) -> dict:
    """鑺傜偣 5锛氱敓鎴愭渶缁堝洖绛?""
    prompt_text = load_prompt("rag_summary_prompt")
    prompt = PromptTemplate.from_template(prompt_text)
    chain = prompt | init_manager.chat_model

    context = "\n\n".join(state["reranked"])
    response = await chain.ainvoke({
        "context": context,
        "question": state["query"],
    })
    return {"answer": response.content}


# ===== 缁勮鍥?=====

def create_rag_graph():
    """
    鍒涘缓 RAG StateGraph

    鍥剧粨鏋勶細
        START 鈫?hyde 鈫?[retrieve_kb | retrieve_notes] 鈫?rerank 鈫?should_retry?
                                                                                    鈹溾攢 generate 鈫?END
                                                                                    鈹斺攢 rewrite 鈫?hyde锛堥噸璇曪級
    """
    graph = StateGraph(RagState)

    # 娣诲姞鑺傜偣
    graph.add_node("hyde", hyde_node)
    graph.add_node("retrieve_kb", retrieve_kb_node)
    graph.add_node("retrieve_notes", retrieve_notes_node)
    graph.add_node("rerank", rerank_node)
    graph.add_node("rewrite", rewrite_query_node)
    graph.add_node("generate", generate_node)

    # 璁剧疆鍏ュ彛
    graph.set_entry_point("hyde")

    # hyde 鈫?骞惰妫€绱紙涓ゆ潯杈瑰悓鏃跺嚭鍙戯級
    graph.add_edge("hyde", "retrieve_kb")
    graph.add_edge("hyde", "retrieve_notes")

    # 涓や釜妫€绱㈣妭鐐?鈫?rerank锛坮erank 绛変袱涓兘瀹屾垚锛?    graph.add_edge("retrieve_kb", "rerank")
    graph.add_edge("retrieve_notes", "rerank")

    # rerank 鈫?鏉′欢璺敱
    graph.add_conditional_edges(
        "rerank",
        should_retry,
        {"rewrite": "rewrite", "generate": "generate"},
    )

    # rewrite 鈫?鍥炲埌 hyde锛堥噸璇曞惊鐜級
    graph.add_edge("rewrite", "hyde")

    # generate 鈫?缁撴潫
    graph.add_edge("generate", END)

    return graph.compile()


# ===== 浣跨敤绀轰緥 =====

async def rag_graph_demo():
    """婕旂ず RAG 鍥?""
    rag_app = create_rag_graph()

    result = await rag_app.ainvoke({
        "query": "浠€涔堟槸姊害涓嬮檷锛?,
        "user_id": "user-123",
        "retry_count": 0,
    })

    print(f"鍥炵瓟: {result['answer']}")
    print(f"閲嶈瘯娆℃暟: {result.get('retry_count', 0)}")
    print(f"妫€绱㈢粨鏋滄暟: {len(result['reranked'])}")
```

### 5.3 鍥剧粨鏋?
```
                鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                鈹? START  鈹?                鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹?                     鈫?                鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                鈹? hyde   鈹?鈫?鐢熸垚鍋囪鏂囨。
                鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹?              鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹粹攢鈹€鈹€鈹€鈹€鈹€鈹?              鈫?            鈫?     鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?     鈹?retrieve_kb  鈹? 鈹?retrieve_notes   鈹?鈫?骞惰妫€绱?     鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?              鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                     鈫?                鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                鈹?rerank  鈹?鈫?鍚堝苟閲嶆帓搴?                鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹?                     鈫?              should_retry?
              鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹粹攢鈹€鈹€鈹€鈹€鈹€鈹?              鈫?            鈫?        鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?        鈹?rewrite  鈹? 鈹?generate 鈹?鈫?鐢熸垚鍥炵瓟
        鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹?             鈹?             鈫?             鈹斺攢鈹€鈫?hyde    END
             锛堥噸璇曞惊鐜級
```

### 5.4 缁冧範浠诲姟

1. 杩愯鍥撅紝瑙傚療骞惰妫€绱㈢殑鎵ц椤哄簭
2. 淇敼 `should_retry` 鐨勯槇鍊硷紝瑙傚療閲嶈瘯琛屼负
3. 鍦?`rerank` 鑺傜偣鍚庡姞涓€涓?`quality_check` 鑺傜偣锛岀敤 LLM 璇勪及妫€绱㈣川閲?
---

## 6. 闃舵 4锛氶珮绾?
> **鐩爣**锛氬 Agent 鍗忎綔
> **鏀瑰姩鏂囦欢**锛氭柊寤?`agent/graph/multi_agent.py`
> **瀛︿範姒傚康**锛氬瓙鍥撅紙Subgraph锛夈€丄gent 闂撮€氫俊

### 6.1 鏋舵瀯璁捐

```
鐢ㄦ埛鏌ヨ
  鈫?[router] 鈹€鈹€鈹€鈹€ 鍒嗘瀽鎰忓浘锛岃矾鐢卞埌涓撳 Agent
  鈹溾攢鈹€鈫?[note_agent]     鈹€鈹€ 绗旇鐩稿叧锛坰earch_notes, create_note, get_related锛?  鈹溾攢鈹€鈫?[rag_agent]      鈹€鈹€ 鐭ヨ瘑搴撻棶绛旓紙rag_summary锛?  鈹斺攢鈹€鈫?[review_agent]   鈹€鈹€ 鍥為【绠＄悊锛坓et_today_reviews, mark_reviewed锛?          鈫?  [synthesizer] 鈹€鈹€ 鍚堝苟澶氫釜涓撳鐨勭粨鏋?鈫?鏈€缁堝洖绛?```

### 6.2 浠ｇ爜妗嗘灦

```python
# agent/graph/multi_agent.py
"""
闃舵 4锛氬 Agent 鍗忎綔
姣忎釜涓撳 Agent 鏄竴涓瓙鍥撅紝router 鍐冲畾婵€娲诲摢浜涗笓瀹?"""

from typing import TypedDict, Literal
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import create_react_agent

from app.agent.agent import AgentFactory
from app.agent.agent_tools import *
from app.utils.prompt_loader import load_prompt


class MultiAgentState(TypedDict):
    query: str
    user_id: str
    route: str                    # router 鐨勫喅绛栫粨鏋?    note_result: str              # note_agent 鐨勮緭鍑?    rag_result: str               # rag_agent 鐨勮緭鍑?    review_result: str            # review_agent 鐨勮緭鍑?    final_answer: str


agent_factory = AgentFactory()
chat_model = agent_factory._create_chat_model()


# ===== Router 鑺傜偣 =====

async def router_node(state: MultiAgentState) -> dict:
    """鍒嗘瀽鐢ㄦ埛鎰忓浘锛屽喅瀹氳矾鐢卞埌鍝釜涓撳"""
    routing_prompt = SystemMessage(content="""浣犳槸涓€涓矾鐢卞櫒銆?    鏍规嵁鐢ㄦ埛鏌ヨ锛屽垽鏂簲璇ョ敱鍝釜涓撳澶勭悊锛?    - "note": 绗旇鐩稿叧鎿嶄綔锛堟悳绱€佸垱寤恒€佸叧鑱旀帹鑽愩€佺粺璁★級
    - "rag": 鐭ヨ瘑搴撻棶绛旓紙妫€绱㈡枃妗ｃ€佺敓鎴愭憳瑕侊級
    - "review": 鍥為【绠＄悊锛堜粖鏃ュ洖椤俱€佹爣璁板凡鍥為【锛?    - "multiple": 闇€瑕佸涓笓瀹跺崗浣?
    鍙繑鍥炰笂杩板叧閿瘝涔嬩竴銆?"")

    response = await chat_model.ainvoke([
        routing_prompt,
        HumanMessage(content=state["query"]),
    ])

    route = response.content.strip().lower()
    return {"route": route}


# ===== 涓撳 Agent 鑺傜偣 =====

async def note_agent_node(state: MultiAgentState) -> dict:
    """绗旇涓撳 Agent"""
    note_agent = create_react_agent(
        model=chat_model,
        tools=[search_notes_tool, create_note_tool, get_related_notes_tool, get_note_stats_tool],
        prompt=SystemMessage(content="浣犳槸绗旇绠＄悊涓撳锛岃礋璐ｆ悳绱€佸垱寤哄拰绠＄悊鐢ㄦ埛鐨勭瑪璁般€?),
    )

    result = await note_agent.ainvoke(
        {"messages": [HumanMessage(content=state["query"])]},
        config={"configurable": {"thread_id": f"note-{state['user_id']}"}},
    )
    return {"note_result": result["messages"][-1].content}


async def rag_agent_node(state: MultiAgentState) -> dict:
    """RAG 涓撳 Agent"""
    rag_agent = create_react_agent(
        model=chat_model,
        tools=[rag_summary_tools],
        prompt=SystemMessage(content="浣犳槸鐭ヨ瘑搴撻棶绛斾笓瀹讹紝璐熻矗浠庣煡璇嗗簱涓绱俊鎭苟鐢熸垚鎽樿銆?),
    )

    result = await rag_agent.ainvoke(
        {"messages": [HumanMessage(content=state["query"])]},
        config={"configurable": {"thread_id": f"rag-{state['user_id']}"}},
    )
    return {"rag_result": result["messages"][-1].content}


async def review_agent_node(state: MultiAgentState) -> dict:
    """鍥為【涓撳 Agent"""
    review_agent = create_react_agent(
        model=chat_model,
        tools=[get_today_reviews_tool, mark_reviewed_tool],
        prompt=SystemMessage(content="浣犳槸瀛︿範鍥為【涓撳锛岃礋璐ｇ鐞嗙敤鎴风殑闂撮殧閲嶅澶嶄範銆?),
    )

    result = await review_agent.ainvoke(
        {"messages": [HumanMessage(content=state["query"])]},
        config={"configurable": {"thread_id": f"review-{state['user_id']}"}},
    )
    return {"review_result": result["messages"][-1].content}


# ===== 璺敱鍑芥暟 =====

def route_to_expert(state: MultiAgentState) -> list[str]:
    """鏍规嵁 router 鐨勫喅绛栵紝杩斿洖瑕佹縺娲荤殑鑺傜偣鍒楄〃"""
    route = state["route"]
    targets = []

    if route in ("note", "multiple"):
        targets.append("note_agent")
    if route in ("rag", "multiple"):
        targets.append("rag_agent")
    if route in ("review", "multiple"):
        targets.append("review_agent")

    # 榛樿璧?RAG
    if not targets:
        targets.append("rag_agent")

    return targets


# ===== 鍚堟垚鑺傜偣 =====

async def synthesizer_node(state: MultiAgentState) -> dict:
    """鍚堝苟澶氫釜涓撳鐨勭粨鏋?""
    parts = []
    if state.get("note_result"):
        parts.append(f"銆愮瑪璁颁笓瀹躲€慭n{state['note_result']}")
    if state.get("rag_result"):
        parts.append(f"銆愮煡璇嗗簱涓撳銆慭n{state['rag_result']}")
    if state.get("review_result"):
        parts.append(f"銆愬洖椤句笓瀹躲€慭n{state['review_result']}")

    if len(parts) == 1:
        return {"final_answer": parts[0]}

    # 澶氫釜缁撴灉鏃剁敤 LLM 鍚堟垚
    synthesis_prompt = SystemMessage(content="""浣犳槸淇℃伅鍚堟垚涓撳銆?    灏嗗涓笓瀹剁殑鍥炵瓟鏁村悎鎴愪竴涓繛璐殑鏈€缁堝洖绛斻€?    淇濈暀姣忎釜涓撳鐨勫叧閿俊鎭紝鍘婚櫎鍐椾綑銆?"")

    response = await chat_model.ainvoke([
        synthesis_prompt,
        HumanMessage(content="\n\n".join(parts)),
    ])
    return {"final_answer": response.content}


# ===== 缁勮鍥?=====

def create_multi_agent_graph():
    graph = StateGraph(MultiAgentState)

    graph.add_node("router", router_node)
    graph.add_node("note_agent", note_agent_node)
    graph.add_node("rag_agent", rag_agent_node)
    graph.add_node("review_agent", review_agent_node)
    graph.add_node("synthesizer", synthesizer_node)

    graph.set_entry_point("router")

    # router 鈫?鏉′欢璺敱鍒颁笓瀹讹紙鍙互骞惰婵€娲诲涓級
    graph.add_conditional_edges(
        "router",
        route_to_expert,
        # 娉ㄦ剰锛氬涓洰鏍囦細骞惰鎵ц
        {"note_agent": "note_agent", "rag_agent": "rag_agent", "review_agent": "review_agent"},
    )

    # 鎵€鏈変笓瀹?鈫?synthesizer
    graph.add_edge("note_agent", "synthesizer")
    graph.add_edge("rag_agent", "synthesizer")
    graph.add_edge("review_agent", "synthesizer")

    # synthesizer 鈫?END
    graph.add_edge("synthesizer", END)

    return graph.compile()
```

### 6.3 缁冧範浠诲姟

1. 娴嬭瘯鍗曚竴鎰忓浘锛?鎼滅储绗旇"锛夆啋 鍙湁 note_agent 琚縺娲?2. 娴嬭瘯澶嶅悎鎰忓浘锛?鎼滅储绗旇骞跺府鎴戝洖椤?锛夆啋 涓や釜 agent 骞惰
3. 缁欐瘡涓笓瀹?Agent 鍔犱笉鍚岀殑绯荤粺鎻愮ず璇嶏紝瑙傚療琛屼负宸紓

---

## 7. 闃舵 5锛氶珮绾?
> **鐩爣**锛欻uman-in-the-loop 鈥斺€?鍒涘缓绗旇鍓嶆殏鍋滐紝绛夌敤鎴风‘璁?> **瀛︿範姒傚康**锛歩nterrupt_before銆佺姸鎬佹仮澶?
### 7.1 浠ｇ爜绀轰緥

```python
# agent/graph/human_in_loop.py
"""
闃舵 5锛欻uman-in-the-loop
鍦ㄥ垱寤虹瑪璁扮瓑鎿嶄綔鍓嶆殏鍋滐紝绛夌敤鎴风‘璁ゅ悗鎵嶆墽琛?"""

from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage

from app.agent.agent import AgentFactory
from app.agent.agent_tools import *

agent_factory = AgentFactory()
chat_model = agent_factory._create_chat_model()
tools = [
    rag_summary_tools, what_time_is_now, get_user_info_tools,
    search_notes_tool, get_note_stats_tool, get_today_reviews_tool,
    mark_reviewed_tool,
    create_note_tool,        # 鈫?杩欎釜宸ュ叿鎵ц鍓嶈鏆傚仠
    get_related_notes_tool,
]


def create_human_in_loop_agent():
    """鍒涘缓甯?human-in-the-loop 鐨?Agent"""
    checkpointer = MemorySaver()

    return create_react_agent(
        model=chat_model,
        tools=tools,
        checkpointer=checkchecker,
        # 鍏抽敭锛氬湪鎵ц create_note_tool 涔嬪墠鏆傚仠
        interrupt_before=["tools"],  # 鏆傚仠鎵€鏈夊伐鍏疯皟鐢?    )


async def human_in_loop_demo():
    """婕旂ず human-in-the-loop 娴佺▼"""
    agent = create_human_in_loop_agent()
    thread_id = "hil-demo"

    # ===== 绗?1 姝ワ細鐢ㄦ埛鍙戦€佽姹?=====
    print("鐢ㄦ埛: 甯垜鍒涘缓涓€绡囧叧浜?LangGraph 鐨勭瑪璁?)

    result = await agent.ainvoke(
        {"messages": [HumanMessage(content="甯垜鍒涘缓涓€绡囧叧浜?LangGraph 鐨勭瑪璁?)]},
        config={"configurable": {"thread_id": thread_id}},
    )

    # Agent 鍐冲畾璋冪敤 create_note_tool锛屼絾鍦ㄦ墽琛屽墠鏆傚仠浜?    # 鎴戜滑鍙互妫€鏌?Agent 鐨勫喅绛?    last_msg = result["messages"][-1]
    print(f"Agent 鎯宠皟鐢? {last_msg.tool_calls}")

    # ===== 绗?2 姝ワ細鍚戠敤鎴风‘璁?=====
    # 鍦ㄥ疄闄呭簲鐢ㄤ腑锛岃繖閲屼細閫氳繃 SSE 鎺ㄩ€佺粰鍓嶇锛岀瓑鐢ㄦ埛鐐瑰嚮纭
    user_confirmed = True  # 妯℃嫙鐢ㄦ埛纭

    if not user_confirmed:
        # 鐢ㄦ埛鎷掔粷 鈫?淇敼鏌ヨ閲嶆柊寮€濮?        result = await agent.ainvoke(
            {"messages": [HumanMessage(content="绠椾簡锛屼笉鍒涘缓浜?)]},
            config={"configurable": {"thread_id": thread_id}},
        )
    else:
        # 鐢ㄦ埛纭 鈫?浠庝腑鏂缁х画鎵ц
        result = await agent.ainvoke(
            None,  # 浼?None 琛ㄧず浠庝笂娆′腑鏂缁х画
            config={"configurable": {"thread_id": thread_id}},
        )

    print(f"鏈€缁堝洖绛? {result['messages'][-1].content}")
```

### 7.2 鍦ㄤ綘鐨勯」鐩腑闆嗘垚

鍓嶇娴佺▼锛?```
1. 鐢ㄦ埛鍙戦€佹秷鎭?鈫?鍚庣璋冪敤 agent.ainvoke()
2. Agent 鍐冲畾璋冪敤 create_note 鈫?鍚庣妫€娴嬪埌涓柇
3. 鍚庣閫氳繃 SSE 鎺ㄩ€?{"type": "confirm_required", "tool": "create_note", "args": {...}}
4. 鍓嶇寮瑰嚭纭瀵硅瘽妗?5. 鐢ㄦ埛鐐瑰嚮"纭" 鈫?鍓嶇鍙?POST /chat/confirm
6. 鍚庣璋冪敤 agent.ainvoke(None, ...) 缁х画鎵ц
7. 鍚庣閫氳繃 SSE 鎺ㄩ€佹墽琛岀粨鏋?```

### 7.3 缁冧範浠诲姟

1. 瀹炵幇"鍒犻櫎绗旇鍓嶅繀椤荤‘璁?鐨勯€昏緫
2. 淇敼涓柇鏉′欢锛屽彧瀵?`create_note_tool` 鏆傚仠锛堟彁绀猴細闇€瑕佽嚜瀹氫箟 StateGraph 鑰岄潪鐢?prebuilt锛?3. 鍦ㄥ墠绔坊鍔犵‘璁ゅ璇濇 UI

---

## 8. 闃舵 6锛氶珮绾?
> **鐩爣**锛氱敤 LangGraph Checkpointer 鏇挎崲鎵嬪啓鐨?session_manager
> **鏀瑰姩鏂囦欢**锛歚agent.py`銆乣chat.py`锛堣矾鐢憋級
> **瀛︿範姒傚康**锛歊edisSaver銆乼hread-based session銆乻tate replay

### 8.1 鐜版湁 session_manager 鐨勯棶棰?
```python
# 鐜版湁鏂瑰紡锛氭墜鍔ㄧ鐞嗕細璇濆巻鍙?# session_manager.py
history = await sm.session_manager.get_history(session_id, user_id)  # 鎵嬪姩璇诲彇
# ... 鎵ц Agent ...
await sm.session_manager.add_message(session_id, user_id, query, response)  # 鎵嬪姩鍐欏叆
```

### 8.2 鐢?RedisSaver 鏇挎崲

```python
# agent/graph/with_checkpointer.py
"""
闃舵 6锛氱敤 RedisSaver 鏇挎崲 session_manager
浼氳瘽鐘舵€佽嚜鍔ㄦ寔涔呭寲鍒?Redis锛屼笉闇€瑕佹墜鍔ㄧ鐞?"""

from langgraph.checkpoint.redis import RedisSaver
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage
import os

# ===== 鍒涘缓 Redis-backed Agent =====

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/2")

def create_persistent_agent():
    """鍒涘缓甯?Redis 鎸佷箙鍖栫殑 Agent"""
    checkpointer = RedisSaver(redis_url=redis_url)

    return create_react_agent(
        model=chat_model,
        tools=tools,
        checkpointer=checkpointer,
    )


# ===== 浣跨敤鏂瑰紡 =====

async def chat_with_persistence():
    """浼氳瘽鑷姩鎸佷箙鍖栧埌 Redis"""
    agent = create_persistent_agent()

    # thread_id = 鐢ㄦ埛ID + 浼氳瘽ID锛屼繚璇佸敮涓€
    thread_id = "user-123:session-abc"
    config = {"configurable": {"thread_id": thread_id}}

    # 绗竴杞璇?    await agent.ainvoke(
        {"messages": [HumanMessage(content="甯垜鎼滅储娣卞害瀛︿範绗旇")]},
        config=config,
    )
    # 鈫?鑷姩淇濆瓨鍒?Redis锛屼笉闇€瑕佹墜鍔?add_message

    # 绗簩杞璇濓紙鍗充娇鏈嶅姟閲嶅惎锛孯edis 涓殑鐘舵€佷粛鍦級
    result = await agent.ainvoke(
        {"messages": [HumanMessage(content="绗竴绡囩殑璇︾粏鍐呭")]},
        config=config,
    )
    # 鈫?Agent 鑷姩璁板緱涓婁竴杞殑鎼滅储缁撴灉

    # 鏌ョ湅瀹屾暣鍘嗗彶
    state = await agent.get_state(config)
    for msg in state.values["messages"]:
        print(f"{msg.type}: {msg.content[:50]}...")
```

### 8.3 鍙互鍒犻櫎鐨勪唬鐮?
杩佺Щ瀹屾垚鍚庯紝浠ヤ笅浠ｇ爜鍙互閫愭鍒犻櫎锛?
| 鏂囦欢 | 鍙垹闄ょ殑鍐呭 |
|------|------------|
| `session_manager.py` | `get_history()`銆乣add_message()` |
| `agent.py` | `_build_chat_history()`銆佹墜鍔ㄥ巻鍙茬鐞嗛€昏緫 |
| `chat.py` | 璋冪敤 `session_manager` 鐨勪唬鐮?|

### 8.4 缁冧範浠诲姟

1. 鍚姩 Redis锛岀敤 RedisSaver 鏇挎崲 MemorySaver
2. 閲嶅惎鍚庣鏈嶅姟锛岄獙璇佷細璇濈姸鎬佹槸鍚︽寔涔呭寲
3. 鐢?`redis-cli` 鏌ョ湅 Redis 涓殑 checkpoint 鏁版嵁缁撴瀯

---

## 9. 璋冭瘯鎶€宸?
### 9.1 LangSmith 鍙鍖?
```python
# .env 涓厤缃?LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your-key

# LangGraph 鑷姩涓婃姤鍒?LangSmith
# 鍦?https://smith.langchain.com 鍙互鐪嬪埌锛?# - 鍥剧粨鏋勫彲瑙嗗寲
# - 姣忎釜鑺傜偣鐨勮緭鍏?杈撳嚭
# - 姣忎竴姝ョ殑 state 蹇収
# - 宸ュ叿璋冪敤璇︽儏
# - 鑰楁椂鍒嗘瀽
```

### 9.2 鎵撳嵃 State 蹇収

```python
# 鍦ㄤ换浣曡妭鐐逛腑鎵撳嵃褰撳墠 state
async def agent_node(state: AgentState) -> dict:
    print(f"褰撳墠娑堟伅鏁? {len(state['messages'])}")
    print(f"鏈€鍚庝竴鏉℃秷鎭? {state['messages'][-1]}")
    print(f"鎬濊€冩楠? {state.get('thinking_steps', [])}")
    # ...

# 鎴栬€呭湪璋冪敤鍚庢煡鐪嬪畬鏁?state
result = await agent.ainvoke(input, config)
print(f"鏈€缁?state keys: {result.keys()}")
print(f"娑堟伅鍘嗗彶: {len(result['messages'])} 鏉?)
```

### 9.3 鑾峰彇鍥剧粨鏋?
```python
agent = create_custom_agent()

# 鎵撳嵃鍥剧粨鏋?print(agent.get_graph().draw_ascii())

# 杈撳嚭绫讳技锛?#           +-----------+
#           | __start__ |
#           +-----------+
#                 |
#                 v
#           +---------+
#           |  agent  |
#           +---------+
#             /     \
#          tools    __end__
```

### 9.4 鍥炴斁鍜屽垎鏀?
```python
# 鑾峰彇鏌愪釜鏃堕棿鐐圭殑 state 蹇収
states = list(agent.get_state_history(config))
print(f"鍏辨湁 {len(states)} 涓揩鐓?)

# 鍥炴斁鍒扮 3 涓揩鐓?config_at_3 = states[3].config
result = await agent.ainvoke(None, config=config_at_3)
# 鈫?浠庣 3 姝ラ噸鏂板紑濮嬶紝璧颁笉鍚岀殑璺緞
```

---

## 瀛︿範杩涘害妫€鏌ヨ〃

- [ ] 闃舵 1锛歚create_react_agent` 鏇挎崲 `AgentExecutor`
- [ ] 闃舵 2锛氳嚜瀹氫箟 `StateGraph` + 鏉′欢杈?- [ ] 闃舵 3锛歊AG 绠￠亾鍥?+ 骞惰鑺傜偣 + 閲嶈瘯寰幆
- [ ] 闃舵 4锛氬 Agent 鍗忎綔 + 瀛愬浘
- [ ] 闃舵 5锛欻uman-in-the-loop + interrupt
- [ ] 闃舵 6锛歊edisSaver 鏇挎崲 session_manager
- [ ] 鑳界敤 LangSmith 鍙鍖栬皟璇曞浘
- [ ] 鑳界敤 `get_state_history` 鍥炴斁鍜屽垎鏀?
