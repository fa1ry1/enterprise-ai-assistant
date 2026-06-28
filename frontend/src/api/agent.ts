import type { AgentRequest, AgentSSEEvent } from '@/types/agent';

/**
 * Stream an agent response using fetch + SSE.
 * Returns an async generator that yields SSE events.
 */
export async function* streamAgent(
  request: AgentRequest,
  token: string,
): AsyncGenerator<AgentSSEEvent> {
  const response = await fetch('/api/v1/agent', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    throw new Error(`Agent request failed: ${response.status}`);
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
        const event = JSON.parse(dataStr) as AgentSSEEvent;
        yield event;
      } catch {
        // Skip malformed lines
      }
    }
  }
}
