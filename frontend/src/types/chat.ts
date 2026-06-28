export interface SourceCitation {
  document_name: string;
  page_number: number | null;
  chunk_id: number;
  score: number;
  preview: string;
}

export interface Conversation {
  id: number;
  user_id: number;
  title: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface ConversationListResponse {
  items: Conversation[];
  total: number;
}

export interface Message {
  id: number;
  conversation_id: number;
  role: 'user' | 'assistant';
  content: string;
  sources: SourceCitation[] | null;
  created_at: string | null;
}

export interface ChatRequest {
  question: string;
  conversation_id?: number;
}

export interface SSEEvent {
  type: 'sources' | 'token' | 'done' | 'error';
  sources?: SourceCitation[];
  content?: string;
  message_id?: number;
  conversation_id?: number;
  message?: string;
}
