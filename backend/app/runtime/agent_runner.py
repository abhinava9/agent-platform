import asyncio
from datetime import datetime
from typing import Annotated, TypedDict
import operator

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage, BaseMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from app.config import settings
from app.runtime.tools import get_tools_for_agent
from app.db.redis_client import publish, agent_log_channel, global_log_channel

COST_MAP = {
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.015},
    "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
}

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    agent_id: str
    run_id: str
    iterations: int
    max_iterations: int

def build_llm(provider, model, max_tokens):
    if provider == "anthropic":
        return ChatAnthropic(model=model, api_key=settings.anthropic_api_key, max_tokens=max_tokens)
    return ChatOpenAI(model=model, api_key=settings.openai_api_key, max_tokens=max_tokens)

def estimate_cost(model, input_tokens, output_tokens):
    rates = COST_MAP.get(model, {"input": 0.001, "output": 0.002})
    return (input_tokens / 1000 * rates["input"]) + (output_tokens / 1000 * rates["output"])

async def log_event(agent_id, run_id, event_type, data):
    payload = {"agent_id": agent_id, "run_id": run_id, "event_type": event_type,
               "timestamp": datetime.utcnow().isoformat(), **data}
    await publish(agent_log_channel(agent_id), payload)
    await publish(global_log_channel(), payload)

async def run_agent(*, agent_id, run_id, system_prompt, user_input, provider,
                    model, tools, max_tokens, max_iterations, memory_messages=None):
    lc_tools = get_tools_for_agent(tools)
    llm = build_llm(provider, model, max_tokens)
    llm_bound = llm.bind_tools(lc_tools) if lc_tools else llm

    await log_event(agent_id, run_id, "agent_start", {"model": model, "tools": tools, "input": user_input[:200]})

    def should_continue(state: AgentState):
        if state["iterations"] >= state["max_iterations"]:
            return END
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    async def call_model(state: AgentState):
        await log_event(agent_id, run_id, "llm_call", {"iteration": state["iterations"]})
        response = await llm_bound.ainvoke(state["messages"])
        await log_event(agent_id, run_id, "llm_response", {
            "content": (response.content or "")[:300],
            "has_tool_calls": bool(getattr(response, "tool_calls", None)),
        })
        return {"messages": [response], "iterations": state["iterations"] + 1}

    async def call_tools(state: AgentState):
        node = ToolNode(lc_tools)
        result = await node.ainvoke(state)
        for msg in result.get("messages", []):
            if isinstance(msg, ToolMessage):
                await log_event(agent_id, run_id, "tool_result", {
                    "tool": getattr(msg, "name", "unknown"), "result": str(msg.content)[:300]
                })
        return result

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    if lc_tools:
        graph.add_node("tools", call_tools)
        graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
        graph.add_edge("tools", "agent")
    else:
        graph.add_edge("agent", END)
    graph.set_entry_point("agent")
    compiled = graph.compile()

    init_messages: list[BaseMessage] = [SystemMessage(content=system_prompt)]
    if memory_messages:
        for m in memory_messages:
            if m["role"] == "user":
                init_messages.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                init_messages.append(AIMessage(content=m["content"]))
    init_messages.append(HumanMessage(content=user_input))

    final_state = await compiled.ainvoke({
        "messages": init_messages, "agent_id": agent_id, "run_id": run_id,
        "iterations": 0, "max_iterations": max_iterations,
    })

    output = ""
    for msg in reversed(final_state["messages"]):
        if isinstance(msg, AIMessage) and msg.content:
            output = msg.content if isinstance(msg.content, str) else str(msg.content)
            break

    all_text = " ".join(
        (m.content if isinstance(m.content, str) else str(m.content))
        for m in final_state["messages"]
    )
    input_tokens = int(len(all_text.split()) * 1.3)
    output_tokens = int(len(output.split()) * 1.3)
    tokens_used = input_tokens + output_tokens
    cost_usd = estimate_cost(model, input_tokens, output_tokens)

    await log_event(agent_id, run_id, "agent_complete", {
        "output": output[:300], "tokens_used": tokens_used, "cost_usd": round(cost_usd, 6)
    })

    return {"output": output, "tokens_used": tokens_used, "cost_usd": round(cost_usd, 6)}