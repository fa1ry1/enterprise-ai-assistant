"""LLM wrapper: handles both real API calls and mock mode.

When LLM_API_KEY is set:
    Calls OpenAI-compatible API with tool calling support.
When LLM_API_KEY is empty:
    Uses keyword-based routing to simulate tool calling decisions.

Both modes return the same format:
    {
        "content": str | None,       # Direct answer text (if not using tools)
        "tool_calls": list[dict],    # Tool calls to execute (if using tools)
        "reasoning": str,            # Explanation of the decision
    }
"""

import json
import re
from typing import Any

import httpx

from core.config import settings

# Import tool definitions
from agent.tools import weather, time_tool, calculator, rag_search

# All tool definitions for the LLM
ALL_TOOL_DEFINITIONS = [
    weather.TOOL_DEFINITION,
    time_tool.TOOL_DEFINITION,
    calculator.TOOL_DEFINITION,
    rag_search.TOOL_DEFINITION,
]

# Tool name → module mapping
TOOL_MODULES = {
    "get_weather": weather,
    "get_current_time": time_tool,
    "calculate": calculator,
    "search_documents": rag_search,
}

# System prompt for the agent
SYSTEM_PROMPT = """You are an intelligent AI assistant with access to the following tools:

1. **get_weather**: Get current weather for a city
2. **get_current_time**: Get the current date and time
3. **calculate**: Evaluate mathematical expressions
4. **search_documents**: Search the user's uploaded documents using RAG

## Decision Rules:
- If the user asks about weather, temperature, or climate → use get_weather
- If the user asks about the current time or date → use get_current_time
- If the user asks a math question or wants a calculation → use calculate
- If the user asks about information that might be in their documents → use search_documents
- If the question is general knowledge or doesn't need a tool → answer directly

## Important:
- Only call tools when they are necessary to answer the question.
- After receiving tool results, use them to provide a complete answer.
- When using document search results, cite sources using [N] notation.
- Be concise but thorough in your answers.
"""


def has_llm_key() -> bool:
    """Check if a real LLM API key is configured."""
    return bool(settings.LLM_API_KEY)


async def call_llm(messages: list[dict], use_tools: bool = True) -> dict[str, Any]:
    """Call the LLM and return response with optional tool calls.

    Args:
        messages: List of message dicts [{role, content}].
        use_tools: Whether to include tool definitions in the request.

    Returns:
        Dict with:
            - content: Direct answer text (None if tool_calls)
            - tool_calls: List of tool call dicts (empty if direct answer)
            - reasoning: Explanation string
    """
    if not has_llm_key():
        return _mock_llm_decision(messages, use_tools)

    return await _real_llm_call(messages, use_tools)


async def _real_llm_call(
    messages: list[dict], use_tools: bool
) -> dict[str, Any]:
    """Call the OpenAI-compatible API with tool calling."""
    base_url = settings.LLM_BASE_URL.rstrip("/")
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }

    # Build message list with system prompt
    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages

    payload: dict[str, Any] = {
        "model": settings.LLM_MODEL,
        "messages": full_messages,
        "max_tokens": 1000,
        "temperature": 0.7,
    }

    if use_tools:
        payload["tools"] = ALL_TOOL_DEFINITIONS
        payload["tool_choice"] = "auto"

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

    choice = data["choices"][0]
    message = choice["message"]
    finish_reason = choice.get("finish_reason", "")

    # Check if the LLM wants to call tools
    tool_calls = message.get("tool_calls", [])
    content = message.get("content")

    if tool_calls and finish_reason == "tool_calls":
        # Parse tool calls
        parsed_calls = []
        for tc in tool_calls:
            func = tc["function"]
            args = json.loads(func["arguments"]) if func["arguments"] else {}
            parsed_calls.append({
                "id": tc["id"],
                "name": func["name"],
                "args": args,
            })

        reasoning = f"The LLM decided to call tool(s): {', '.join(c['name'] for c in parsed_calls)}"
        return {
            "content": None,
            "tool_calls": parsed_calls,
            "reasoning": reasoning,
        }

    # Direct answer
    reasoning = "The LLM answered directly without using any tools."
    return {
        "content": content or "",
        "tool_calls": [],
        "reasoning": reasoning,
    }


# ---------------------------------------------------------------------------
# Mock LLM: keyword-based routing when no API key is configured
# ---------------------------------------------------------------------------

# Weather keywords
_WEATHER_KEYWORDS = [
    "weather", "temperature", "forecast", "climate",
    "rain", "sunny", "cloudy", "snow", "wind", "humidity",
]
# Time keywords
_TIME_KEYWORDS = [
    "time", "date", "day", "what day", "what time",
    "current time", "today", "now",
]
# Math keywords/patterns
_MATH_PATTERN = re.compile(
    r"(?:calculate|compute|solve|evaluate|what is|what's)\s+"
    r"[\d\s\+\-\*\/\(\)\.\%\^]+"
)
_MATH_EXPRESSION = re.compile(r"[\d\.\s][\d\s\+\-\*\/\(\)\.\%\^]*[\d\)]")


def _mock_llm_decision(
    messages: list[dict], use_tools: bool
) -> dict[str, Any]:
    """Simulate LLM tool-calling decisions using keyword matching.

    This allows the full agent workflow to be tested without an API key.
    """
    if not messages:
        return {
            "content": "I didn't receive a question.",
            "tool_calls": [],
            "reasoning": "No messages provided to the LLM.",
        }

    # Get the last user message
    question = ""
    for msg in reversed(messages):
        if msg["role"] == "user":
            question = msg["content"].lower()
            break

    if not question:
        return {
            "content": "I didn't receive a question.",
            "tool_calls": [],
            "reasoning": "No user question found in messages.",
        }

    # Check for weather-related questions
    if any(kw in question for kw in _WEATHER_KEYWORDS):
        city = _extract_city(question)
        if city:
            return {
                "content": None,
                "tool_calls": [{
                    "id": "mock_weather_call",
                    "name": "get_weather",
                    "args": {"city": city},
                }],
                "reasoning": (
                    f"Detected weather-related question. "
                    f"Calling get_weather tool for city: '{city}'."
                ),
            }

    # Check for time-related questions
    if any(kw in question for kw in _TIME_KEYWORDS):
        return {
            "content": None,
            "tool_calls": [{
                "id": "mock_time_call",
                "name": "get_current_time",
                "args": {},
            }],
            "reasoning": (
                "Detected time-related question. "
                "Calling get_current_time tool."
            ),
        }

    # Check for math/calculation questions
    if any(kw in question for kw in ["calculate", "compute", "solve", "evaluate"]):
        expr = _extract_expression(question)
        if expr:
            return {
                "content": None,
                "tool_calls": [{
                    "id": "mock_calc_call",
                    "name": "calculate",
                    "args": {"expression": expr},
                }],
                "reasoning": (
                    f"Detected math question. "
                    f"Calling calculate tool with expression: '{expr}'."
                ),
            }

    # Check for pure math expressions (e.g., "2 + 3 * 4")
    math_match = _MATH_EXPRESSION.search(question)
    if math_match and any(c in question for c in "+-*/"):
        expr = math_match.group().strip()
        return {
            "content": None,
            "tool_calls": [{
                "id": "mock_calc_call",
                "name": "calculate",
                "args": {"expression": expr},
            }],
            "reasoning": (
                f"Detected a mathematical expression. "
                f"Calling calculate tool with: '{expr}'."
            ),
        }

    # Default: try RAG search (document knowledge base)
    return {
        "content": None,
        "tool_calls": [{
            "id": "mock_rag_call",
            "name": "search_documents",
            "args": {"query": messages[-1]["content"]},
        }],
        "reasoning": (
            "No specific tool pattern detected. "
            "Defaulting to document search (RAG) to check if the answer "
            "is in the user's uploaded documents."
        ),
    }


def _extract_city(question: str) -> str | None:
    """Extract city name from a weather-related question."""
    # Pattern: "weather in [City]", "weather for [City]", "in [City]"
    patterns = [
        r"weather\s+(?:in|for|at)\s+([a-zA-Z\s]+?)(?:\?|$|,|\.)",
        r"(?:in|at|for)\s+([A-Z][a-zA-Z\s]+?)(?:\?|$|,|\.|what|how)",
        r"temperature\s+(?:in|for|at)\s+([a-zA-Z\s]+?)(?:\?|$|,|\.)",
    ]
    for pattern in patterns:
        match = re.search(pattern, question, re.IGNORECASE)
        if match:
            city = match.group(1).strip().rstrip("?.,!")
            # Clean up common suffixes
            city = re.sub(r"\s+(today|now|please|right now)$", "", city, flags=re.IGNORECASE)
            if len(city) > 1:
                return city.title()
    return None


def _extract_expression(question: str) -> str | None:
    """Extract math expression from a calculation question."""
    # Try to find expression after keywords
    patterns = [
        r"(?:calculate|compute|solve|evaluate|what is|what's)\s+(.+?)(?:\?|$)",
        r"=\s*(.+?)(?:\?|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, question, re.IGNORECASE)
        if match:
            expr = match.group(1).strip().rstrip("?.,!")
            # Validate it looks like a math expression
            if any(c in expr for c in "+-*/") or any(c.isdigit() for c in expr):
                return expr
    return None


async def generate_final_answer(
    question: str,
    tool_results: list[dict],
    messages: list[dict],
) -> str:
    """Generate the final answer after tool execution.

    Args:
        question: The original user question.
        tool_results: Results from executed tools.
        messages: Full conversation history.

    Returns:
        The final answer string.
    """
    if not has_llm_key():
        return _mock_final_answer(question, tool_results)

    return await _real_final_answer(question, tool_results, messages)


async def _real_final_answer(
    question: str,
    tool_results: list[dict],
    messages: list[dict],
) -> str:
    """Generate final answer using the real LLM API."""
    # Build context from tool results
    tool_context = []
    for tr in tool_results:
        module = TOOL_MODULES.get(tr["name"])
        if module:
            tool_context.append(
                f"Tool: {tr['name']}\nResult: {module.format_result(tr['result'])}"
            )

    context_block = "\n\n".join(tool_context) if tool_context else "No tool results."

    prompt = (
        f"The user asked: {question}\n\n"
        f"You used tools and got these results:\n{context_block}\n\n"
        f"Please provide a clear, helpful answer based on these results."
    )

    base_url = settings.LLM_BASE_URL.rstrip("/")
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 800,
        "temperature": 0.7,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

    return data["choices"][0]["message"]["content"]


def _mock_final_answer(
    question: str, tool_results: list[dict]
) -> str:
    """Generate a mock final answer based on tool results."""
    if not tool_results:
        return (
            "I couldn't find the information needed to answer your question. "
            "Please try rephrasing or upload relevant documents."
        )

    parts = []
    for tr in tool_results:
        name = tr["name"]
        result = tr["result"]
        module = TOOL_MODULES.get(name)

        if module:
            if name == "get_weather":
                parts.append(
                    f"Based on the weather data, here's the current weather "
                    f"for {result['city']}:\n"
                    f"- Temperature: {result['temperature_celsius']}°C "
                    f"({result['temperature_fahrenheit']}°F)\n"
                    f"- Condition: {result['condition']}\n"
                    f"- Humidity: {result['humidity_percent']}%\n"
                    f"- Wind: {result['wind_speed_kmh']} km/h"
                )
            elif name == "get_current_time":
                parts.append(
                    f"The current date and time is "
                    f"{result['weekday']}, {result['date']} "
                    f"at {result['time']} ({result['timezone']})."
                )
            elif name == "calculate":
                if result.get("success"):
                    parts.append(
                        f"The result of {result['expression']} = {result['result']}."
                    )
                else:
                    parts.append(
                        f"I couldn't calculate '{result['expression']}': "
                        f"{result.get('error', 'unknown error')}."
                    )
            elif name == "search_documents":
                if result.get("chunks"):
                    source_list = []
                    for i, src in enumerate(result["sources"]):
                        s = f"[{i+1}] {src['document_name']}"
                        if src.get("page_number"):
                            s += f", Page {src['page_number']}"
                        source_list.append(s)

                    # Get a preview of the first chunk
                    first_chunk = result["chunks"][0]
                    parts.append(
                        f"I found {result['chunk_count']} relevant document chunk(s) "
                        f"from your knowledge base.\n\n"
                        f"Key information: {first_chunk['content'][:300]}...\n\n"
                        f"Sources: {', '.join(source_list)}"
                    )
                else:
                    parts.append(
                        "I searched your document knowledge base but didn't find "
                        "any relevant documents. Please upload documents first."
                    )

    if not parts:
        return "I processed your request but couldn't generate a specific answer."

    return "\n\n".join(parts)
