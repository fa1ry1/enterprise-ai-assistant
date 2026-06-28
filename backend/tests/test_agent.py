"""Tests for the AI agent endpoint.

POST /api/v1/agent — streaming LangGraph agent (Server-Sent Events)

The agent uses a keyword-based mock router when no LLM_API_KEY is set,
so these tests verify tool routing end-to-end without any external API.
"""

API_PREFIX = "/api/v1"


async def test_agent_endpoint_exists(auth_headers, client):
    """The agent endpoint responds 200 and starts an SSE stream."""
    response = await client.post(
        f"{API_PREFIX}/agent",
        headers=auth_headers,
        json={"question": "Hello, who are you?"},
    )
    assert response.status_code == 200
    assert "data:" in response.text
    assert "type" in response.text


async def test_agent_weather_routing(auth_headers, client):
    """A weather question is routed to the weather tool.

    The streamed output should reference the weather tool result
    (weather/London/temperature) in its reasoning or final answer.
    """
    response = await client.post(
        f"{API_PREFIX}/agent",
        headers=auth_headers,
        json={"question": "What is the weather in London?"},
    )
    assert response.status_code == 200
    text = response.text.lower()
    assert ("weather" in text) or ("london" in text) or ("temperature" in text)


async def test_agent_calculator_routing(auth_headers, client):
    """A calculation question is routed to the calculator tool.

    'calculate 2 + 3' should produce a result that mentions 5.
    """
    response = await client.post(
        f"{API_PREFIX}/agent",
        headers=auth_headers,
        json={"question": "calculate 2 + 3"},
    )
    assert response.status_code == 200
    text = response.text.lower()
    # The calculator result for 2 + 3 is 5.
    assert "5" in response.text
    assert ("result" in text) or ("calculate" in text) or ("=" in text)


async def test_agent_requires_auth(client):
    """Calling the agent endpoint without a token is rejected with 401."""
    response = await client.post(
        f"{API_PREFIX}/agent", json={"question": "hello"}
    )
    assert response.status_code == 401
