import client from './client';
import type {
  ConversationListResponse,
  Message,
  ChatRequest,
  SSEEvent,
} from '@/types/chat';

/**
 * Stream a chat response using fetch + SSE.
 * Returns an async generator that yields SSE events.
 */
export async function* streamChat(
  request: ChatRequest,
  token: string,
): AsyncGenerator<SSEEvent> {
  const response = await fetch('/api/v1/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    throw new Error(`Chat failed: ${response.status}`);
  }

  const reader = response.body?.getReader();
  if (!reader) throw new Error('No response body');

  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      const dataStr = line.slice(6).trim();
      if (!dataStr) continue;
      try {
        const event = JSON.parse(dataStr) as SSEEvent;
        yield event;
      } catch {
        // Skip malformed lines
      }
    }
  }
}

export async function listConversations(): Promise<ConversationListResponse> {
  const response = await client.get<ConversationListResponse>('/chat/conversations');
  return response.data;
}

export async function getMessages(conversationId: number): Promise<Message[]> {
  const response = await client.get<Message[]>(`/chat/conversations/${conversationId}/messages`);
  return response.data;
}
