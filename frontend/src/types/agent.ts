/** Agent-related TypeScript types. */

export interface AgentSourceCitation {
  document_name: string;
  page_number: number | null;
  chunk_id: number;
  score: number;
  preview: string;
}

export interface AgentRequest {
  question: string;
  conversation_id?: number;
}

export interface ReasoningStep {
  step: number;
  reasoning_type: 'decision' | 'tool_call' | 'tool_result' | 'answer_generation' | string;
  tool?: string | null;
  args?: Record<string, unknown> | null;
  content: string;
  iteration?: number | null;
  node?: string | null;
}

export interface AgentSSEEvent {
  type: 'reasoning' | 'sources' | 'token' | 'done' | 'error';
  step?: number;
  reasoning_type?: string;
  tool?: string | null;
  args?: Record<string, unknown> | null;
  content?: string;
  iteration?: number | null;
  node?: string | null;
  sources?: AgentSourceCitation[];
  conversation_id?: number;
  message_id?: number;
  message?: string;
}

export interface AgentResult {
  question: string;
  reasoning: ReasoningStep[];
  sources: AgentSourceCitation[];
  answer: string;
  conversationId: number | null;
}
