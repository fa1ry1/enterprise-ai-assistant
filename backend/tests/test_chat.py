"""Tests for the chat endpoints.

POST /api/v1/chat               — streaming RAG chat (Server-Sent Events)
GET  /api/v1/chat/conversations — list the current user's conversations
"""

API_PREFIX = "/api/v1"


async def test_list_conversations_empty(auth_headers, client):
    """A fresh user has no conversations."""
    response = await client.get(
        f"{API_PREFIX}/chat/conversations", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


async def test_chat_endpoint_exists(auth_headers, client):
    """The chat endpoint responds 200 and starts an SSE stream.

    With no documents indexed, the service streams a helpful 'no
    documents' message, but the key contract here is that the endpoint
    is reachable, authenticated, and returns an SSE-formatted body.
    """
    response = await client.post(
        f"{API_PREFIX}/chat",
        headers=auth_headers,
        json={"question": "What is this knowledge base about?"},
    )
    assert response.status_code == 200
    # StreamingResponse emits Server-Sent Events prefixed with "data:"
    assert "data:" in response.text
    # Each SSE event carries a JSON payload with a "type" field
    assert "type" in response.text


async def test_chat_creates_conversation(auth_headers, client):
    """Sending a chat message creates a conversation that is then listed."""
    await client.post(
        f"{API_PREFIX}/chat",
        headers=auth_headers,
        json={"question": "Tell me about my documents"},
    )
    response = await client.get(
        f"{API_PREFIX}/chat/conversations", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["title"]


async def test_chat_requires_auth(client):
    """Calling the chat endpoint without a token is rejected with 401."""
    response = await client.post(
        f"{API_PREFIX}/chat", json={"question": "hello"}
    )
    assert response.status_code == 401
