"""LangGraph agent workflow: ReAct pattern with tools and RAG.

Graph structure:
    START → agent → (conditional) → tools → agent → ... → END

The agent node calls the LLM to decide:
- Call a tool (weather, time, calculator, or RAG search)
- Answer directly (no tools needed)

The tools node executes requested tools and returns results.

State flows through the graph carrying:
- question: The user's original question
- messages: Conversation message history
- reasoning: Step-by-step reasoning log
- tool_calls: Pending tool calls from the agent
- tool_results: Results from executed tools
- sources: RAG source citations (if RAG was used)
- final_answer: The agent's final answer
- iteration: Loop counter (prevents infinite loops)
"""

import asyncio
from typing import Any, TypedDict

from langgraph.graph import StateGraph, START, END

from sqlalchemy.ext.asyncio import AsyncSession

from agent.llm import call_llm, generate_final_answer, TOOL_MODULES
from agent.tools import weather, time_tool, calculator, rag_search
from core.config import settings

# Maximum agent iterations (prevents infinite tool-calling loops)
MAX_ITERATIONS = settings.AGENT_MAX_ITERATIONS


class AgentState(TypedDict, total=False):
    """State that flows through the LangGraph workflow."""

    # Input
    question: str
    messages: list[dict]

    # Agent decision output
    reasoning: list[dict]
    tool_calls: list[dict]

    # Tool execution output
    tool_results: list[dict]
    sources: list[dict]

    # Final output
    final_answer: str

    # Control flow
    iteration: int
    user_id: int
    db: Any  # AsyncSession (not serializable, but needed for RAG)


async def agent_node(state: AgentState) -> dict[str, Any]:
    """Agent decision node: call LLM to decide tools or direct answer.

    This node:
    1. If tools were already executed → generate final answer from results
    2. If first iteration → call LLM to decide tools or answer directly
    """
    messages = state.get("messages", [])
    iteration = state.get("iteration", 0)
    existing_reasoning = state.get("reasoning", [])
    tool_results = state.get("tool_results", [])

    # After tools have been executed, generate the final answer directly
    # (no need to call LLM again for tool decision — prevents infinite loops)
    if tool_results:
        question = state.get("question", "")
        answer = await generate_final_answer(question, tool_results, messages)

        reasoning_entry = {
            "step": len(existing_reasoning) + 1,
            "type": "answer_generation",
            "content": "Tools executed successfully. Generating final answer from tool results.",
            "iteration": iteration + 1,
        }

        return {
            "reasoning": existing_reasoning + [reasoning_entry],
            "tool_calls": [],
            "final_answer": answer,
            "iteration": iteration + 1,
        }

    # First iteration: call LLM to decide tools or answer directly
    response = await call_llm(messages, use_tools=True)

    # Build reasoning log entry
    reasoning_entry = {
        "step": len(existing_reasoning) + 1,
        "type": "decision",
        "content": response["reasoning"],
        "iteration": iteration + 1,
    }

    result: dict[str, Any] = {
        "reasoning": existing_reasoning + [reasoning_entry],
        "iteration": iteration + 1,
    }

    if response["tool_calls"]:
        # Agent wants to use tools
        result["tool_calls"] = response["tool_calls"]
        # Log each tool call
        for tc in response["tool_calls"]:
            result["reasoning"].append({
                "step": len(result["reasoning"]) + 1,
                "type": "tool_call",
                "tool": tc["name"],
                "args": tc["args"],
                "content": f"Calling tool: {tc['name']} with args: {tc['args']}",
            })
    else:
        # Agent answered directly (no tools needed)
        result["tool_calls"] = []
        result["final_answer"] = response["content"]

    return result


async def tool_node(state: AgentState) -> dict[str, Any]:
    """Execute requested tools and return results.

    This node:
    1. Gets tool calls from state
    2. Executes each tool
    3. Returns tool results and updated reasoning
    """
    tool_calls = state.get("tool_calls", [])
    existing_reasoning = state.get("reasoning", [])
    existing_sources = state.get("sources", [])
    user_id = state.get("user_id")
    db = state.get("db")

    results = []
    new_sources = []

    for tc in tool_calls:
        name = tc["name"]
        args = tc["args"]
        result = None

        try:
            if name == "get_weather":
                result = weather.execute(**args)
            elif name == "get_current_time":
                result = time_tool.execute(**args)
            elif name == "calculate":
                result = calculator.execute(**args)
            elif name == "search_documents":
                # RAG search is async and needs db + user_id
                result = await rag_search.execute(
                    query=args.get("query", ""),
                    user_id=user_id,
                    db=db,
                )
                # Extract sources for citation
                if result.get("sources"):
                    new_sources.extend(result["sources"])
            else:
                result = {"error": f"Unknown tool: {name}"}
        except Exception as e:
            result = {"error": str(e)}

        results.append({
            "name": name,
            "args": args,
            "result": result,
        })

        # Log tool result
        module = TOOL_MODULES.get(name)
        formatted = module.format_result(result) if module else str(result)
        existing_reasoning.append({
            "step": len(existing_reasoning) + 1,
            "type": "tool_result",
            "tool": name,
            "content": formatted,
        })

    return {
        "tool_results": results,
        "reasoning": existing_reasoning,
        "sources": existing_sources + new_sources if new_sources else existing_sources,
        "tool_calls": [],  # Clear pending tool calls
    }


def should_use_tools(state: AgentState) -> str:
    """Conditional edge: route to tools or end based on agent decision.

    Returns:
        "tools" if there are pending tool calls, "end" otherwise.
    """
    # Check iteration limit
    iteration = state.get("iteration", 0)
    if iteration >= MAX_ITERATIONS:
        return "end"

    # Check if there are tool calls to execute
    tool_calls = state.get("tool_calls", [])
    if tool_calls:
        return "tools"

    return "end"


def create_agent_graph() -> StateGraph:
    """Create and compile the LangGraph agent workflow.

    Returns a compiled graph that can be invoked with:
        graph.ainvoke(initial_state)
    or streamed with:
        graph.astream(initial_state, stream_mode="updates")
    """
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    # Add edges
    graph.add_edge(START, "agent")

    # Conditional edge: after agent, decide tools or end
    graph.add_conditional_edges(
        "agent",
        should_use_tools,
        {"tools": "tools", "end": END},
    )

    # After tools, go back to agent for next decision
    graph.add_edge("tools", "agent")

    return graph.compile()
