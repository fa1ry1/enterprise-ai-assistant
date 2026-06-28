import { useState, useRef, useEffect, useCallback } from 'react';
import Layout from '@/components/Layout';
import { ChatSkeleton } from '@/components/Skeleton';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import TypingIndicator from '@/components/TypingIndicator';
import { streamChat, listConversations, getMessages } from '@/api/chat';
import type { Conversation, SourceCitation } from '@/types/chat';
import {
  Send,
  Plus,
  MessageSquare,
  Bot,
  User,
  X,
  Sparkles,
  FileText,
  Link2,
  Loader2,
  MessagesSquare,
} from 'lucide-react';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: SourceCitation[];
  streaming?: boolean;
}

/** Format an ISO date string into a short relative time label. */
function formatRelativeTime(dateStr: string | null): string {
  if (!dateStr) return '';
  const date = new Date(dateStr);
  if (Number.isNaN(date.getTime())) return '';
  const diffMs = Date.now() - date.getTime();
  if (diffMs < 0) return 'just now';
  const seconds = Math.floor(diffMs / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  if (days > 7) {
    return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  }
  if (days > 0) return `${days}d ago`;
  if (hours > 0) return `${hours}h ago`;
  if (minutes > 0) return `${minutes}m ago`;
  return 'just now';
}

interface ConversationSidebarProps {
  conversations: Conversation[];
  activeId?: number;
  loading: boolean;
  onSelect: (id: number) => void;
  onNewChat: () => void;
}

/**
 * Conversation list shown in the Layout sidebar (desktop) and inside the
 * mobile drawer. Defined inline within this page file.
 */
function ConversationSidebar({
  conversations,
  activeId,
  loading,
  onSelect,
  onNewChat,
}: ConversationSidebarProps) {
  return (
    <div className="flex flex-col gap-3">
      <button
        onClick={onNewChat}
        className="flex items-center justify-center gap-2 w-full px-3 py-2.5 rounded-lg text-sm font-medium text-white gradient-bg hover:opacity-90 transition-smooth"
      >
        <Plus className="w-4 h-4" />
        New Chat
      </button>

      <div className="flex items-center justify-between px-1">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
          Conversations
        </span>
        <span className="text-[11px] text-muted-foreground">{conversations.length}</span>
      </div>

      <div className="flex flex-col gap-1 overflow-y-auto max-h-[40vh] pr-1 -mr-1">
        {loading ? (
          [...Array(4)].map((_, i) => (
            <div key={i} className="px-3 py-2.5">
              <div className="h-3 w-3/4 rounded bg-muted animate-pulse" />
              <div className="mt-1.5 h-2.5 w-1/3 rounded bg-muted/60 animate-pulse" />
            </div>
          ))
        ) : conversations.length === 0 ? (
          <p className="px-3 py-4 text-center text-xs text-muted-foreground">
            No conversations yet
          </p>
        ) : (
          conversations.map((c) => {
            const active = c.id === activeId;
            return (
              <button
                key={c.id}
                onClick={() => onSelect(c.id)}
                className={`group flex items-start gap-2.5 w-full px-3 py-2.5 rounded-lg text-left transition-smooth ${
                  active
                    ? 'bg-primary/10 text-primary'
                    : 'text-muted-foreground hover:bg-secondary hover:text-foreground'
                }`}
              >
                <MessageSquare
                  className={`w-4 h-4 mt-0.5 flex-shrink-0 ${
                    active ? 'text-primary' : 'text-muted-foreground/70 group-hover:text-foreground'
                  }`}
                />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{c.title || 'New conversation'}</p>
                  <p className="text-[11px] text-muted-foreground/80 mt-0.5">
                    {formatRelativeTime(c.updated_at || c.created_at)}
                  </p>
                </div>
              </button>
            );
          })
        )}
      </div>
    </div>
  );
}

function SourcesPanel({ sources }: { sources: SourceCitation[] }) {
  return (
    <div className="mt-2 rounded-xl border border-border bg-secondary/40 p-3">
      <div className="flex items-center gap-1.5 mb-2">
        <Link2 className="w-3.5 h-3.5 text-primary" />
        <span className="text-xs font-semibold text-muted-foreground">
          Sources ({sources.length})
        </span>
      </div>
      <div className="space-y-1.5">
        {sources.map((src, j) => (
          <div
            key={j}
            className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-card border border-border text-xs"
          >
            <span className="font-semibold text-primary">[{j + 1}]</span>
            <span className="font-medium truncate">{src.document_name}</span>
            {src.page_number != null && (
              <span className="text-muted-foreground">p.{src.page_number}</span>
            )}
            <span className="ml-auto text-muted-foreground">{Math.round(src.score * 100)}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function MessageBubble({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === 'user';
  const isWaiting = !isUser && msg.streaming && !msg.content;

  return (
    <div className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="w-8 h-8 rounded-lg gradient-bg flex items-center justify-center text-white flex-shrink-0">
          <Bot className="w-4 h-4" />
        </div>
      )}
      <div className="max-w-[80%] sm:max-w-[75%]">
        <div
          className={`rounded-2xl px-4 py-3 ${
            isUser
              ? 'gradient-bg text-white rounded-tr-sm'
              : 'bg-card border border-border text-card-foreground rounded-tl-sm card-shadow'
          }`}
        >
          {isUser ? (
            <p className="text-sm whitespace-pre-wrap leading-relaxed">{msg.content}</p>
          ) : isWaiting ? (
            <TypingIndicator />
          ) : (
            <>
              <MarkdownRenderer content={msg.content} />
              {msg.streaming && (
                <span className="inline-block w-1.5 h-4 bg-primary rounded-full ml-0.5 animate-pulse align-middle" />
              )}
            </>
          )}
        </div>
        {!isUser && msg.sources && msg.sources.length > 0 && (
          <SourcesPanel sources={msg.sources} />
        )}
      </div>
      {isUser && (
        <div className="w-8 h-8 rounded-lg bg-secondary flex items-center justify-center flex-shrink-0">
          <User className="w-4 h-4" />
        </div>
      )}
    </div>
  );
}

const SUGGESTED_PROMPTS = [
  {
    icon: FileText,
    title: 'Summarize a document',
    text: 'Summarize the key points of my uploaded documents.',
  },
  {
    icon: Sparkles,
    title: 'Explain a concept',
    text: 'Explain retrieval-augmented generation in simple terms.',
  },
  {
    icon: MessageSquare,
    title: 'Draft an email',
    text: 'Draft a professional email announcing a product launch.',
  },
];

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<number | undefined>(undefined);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationsLoading, setConversationsLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  const scrollRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const stickToBottom = useRef(true);

  const loadConversations = useCallback(async () => {
    setConversationsLoading(true);
    try {
      const res = await listConversations();
      setConversations(res.items ?? []);
    } catch {
      // ignore — sidebar simply stays empty
    } finally {
      setConversationsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  const scrollToBottom = useCallback(() => {
    if (!stickToBottom.current) return;
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  const handleScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
    stickToBottom.current = nearBottom;
  };

  // Auto-resize the textarea up to a max height.
  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = `${Math.min(ta.scrollHeight, 160)}px`;
  }, [input]);

  const handleSelectConversation = useCallback(
    async (id: number) => {
      setHistoryLoading(true);
      setConversationId(id);
      setMobileSidebarOpen(false);
      stickToBottom.current = true;
      try {
        const msgs = await getMessages(id);
        setMessages(
          msgs.map((m) => ({
            role: m.role,
            content: m.content,
            sources: m.sources ?? [],
            streaming: false,
          })),
        );
      } catch {
        setMessages([]);
      } finally {
        setHistoryLoading(false);
        requestAnimationFrame(() => {
          const el = scrollRef.current;
          if (el) el.scrollTop = el.scrollHeight;
        });
      }
    },
    [],
  );

  const handleNewChat = useCallback(() => {
    setMessages([]);
    setConversationId(undefined);
    setInput('');
    setMobileSidebarOpen(false);
    stickToBottom.current = true;
    textareaRef.current?.focus();
  }, []);

  const handleSend = async (override?: string) => {
    const question = (override ?? input).trim();
    if (!question || loading) return;

    setInput('');
    setLoading(true);
    stickToBottom.current = true;

    // Add user message
    setMessages((prev) => [...prev, { role: 'user', content: question }]);

    // Add placeholder assistant message
    setMessages((prev) => [
      ...prev,
      { role: 'assistant', content: '', sources: [], streaming: true },
    ]);

    const token = localStorage.getItem('access_token') || '';

    try {
      const generator = streamChat(
        { question, conversation_id: conversationId },
        token,
      );

      for await (const event of generator) {
        if (event.type === 'sources' && event.sources) {
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1].sources = event.sources;
            return [...updated];
          });
        } else if (event.type === 'token' && event.content) {
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1].content += event.content;
            return [...updated];
          });
        } else if (event.type === 'done') {
          if (event.conversation_id) {
            setConversationId(event.conversation_id);
          }
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1].streaming = false;
            return [...updated];
          });
        } else if (event.type === 'error') {
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1].content =
              `Error: ${event.message || 'Something went wrong'}`;
            updated[updated.length - 1].streaming = false;
            return [...updated];
          });
        }
      }
    } catch {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1].content =
          'Failed to connect to the server. Please try again.';
        updated[updated.length - 1].streaming = false;
        return [...updated];
      });
    } finally {
      setLoading(false);
      // Refresh the conversation list after each response.
      loadConversations();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const sidebar = (
    <ConversationSidebar
      conversations={conversations}
      activeId={conversationId}
      loading={conversationsLoading}
      onSelect={handleSelectConversation}
      onNewChat={handleNewChat}
    />
  );

  return (
    <Layout sidebar={sidebar}>
      <div className="flex h-full flex-col max-h-[calc(100vh-3.5rem)]">
        {/* Messages */}
        <div
          ref={scrollRef}
          onScroll={handleScroll}
          className="flex-1 min-h-0 overflow-y-auto"
        >
          <div className="mx-auto max-w-3xl px-4 sm:px-6 py-6">
            {historyLoading ? (
              <ChatSkeleton />
            ) : messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center text-center py-12 animate-fade-in">
                <div className="w-16 h-16 rounded-2xl gradient-bg flex items-center justify-center text-white mb-5">
                  <Bot className="w-8 h-8" />
                </div>
                <h2 className="text-xl font-semibold mb-2">Ask me anything</h2>
                <p className="text-sm text-muted-foreground max-w-md mb-6">
                  I'll search your uploaded documents and provide answers with source
                  citations. Upload documents first to get started.
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 w-full max-w-2xl">
                  {SUGGESTED_PROMPTS.map((p) => (
                    <button
                      key={p.title}
                      onClick={() => handleSend(p.text)}
                      className="text-left p-4 rounded-xl bg-card border border-border hover:border-primary/40 hover:shadow-sm transition-smooth"
                    >
                      <p.icon className="w-5 h-5 text-primary mb-2" />
                      <p className="text-sm font-medium">{p.title}</p>
                      <p className="text-xs text-muted-foreground mt-1 line-clamp-2">{p.text}</p>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-6">
                {messages.map((msg, i) => (
                  <MessageBubble key={i} msg={msg} />
                ))}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>
        </div>

        {/* Input area */}
        <div className="shrink-0 border-t border-border bg-card/50 glass">
          <div className="mx-auto max-w-3xl px-4 sm:px-6 py-3">
            <div className="flex items-end gap-2 rounded-xl bg-input border border-border p-2">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask a question about your documents..."
                rows={1}
                disabled={loading}
                className="flex-1 bg-transparent resize-none outline-none px-2 py-1.5 text-sm placeholder:text-muted-foreground disabled:opacity-60"
                style={{ maxHeight: 160 }}
              />
              <button
                onClick={() => handleSend()}
                disabled={!input.trim() || loading}
                aria-label="Send message"
                className="flex items-center justify-center w-9 h-9 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 transition-smooth disabled:opacity-40 disabled:cursor-not-allowed flex-shrink-0"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
              </button>
            </div>
            <p className="mt-1.5 text-center text-[11px] text-muted-foreground">
              Press{' '}
              <kbd className="px-1 py-0.5 rounded bg-secondary text-[10px] font-mono">Enter</kbd>{' '}
              to send,{' '}
              <kbd className="px-1 py-0.5 rounded bg-secondary text-[10px] font-mono">
                Shift+Enter
              </kbd>{' '}
              for newline
            </p>
          </div>
        </div>
      </div>

      {/* Mobile conversation toggle (floating, does not affect layout height) */}
      <button
        onClick={() => setMobileSidebarOpen(true)}
        className="lg:hidden fixed top-16 right-3 z-30 flex items-center gap-1.5 px-3 py-2 rounded-full bg-card border border-border card-shadow text-xs font-medium text-muted-foreground hover:text-foreground transition-smooth"
        aria-label="Open conversations"
      >
        <MessagesSquare className="w-4 h-4" />
        Chats
      </button>

      {/* Mobile conversations drawer */}
      {mobileSidebarOpen && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div
            className="absolute inset-0 bg-black/50"
            onClick={() => setMobileSidebarOpen(false)}
          />
          <aside className="relative w-72 max-w-[80vw] h-full bg-sidebar border-r border-border animate-slide-in flex flex-col">
            <div className="flex items-center justify-between px-4 h-14 border-b border-border">
              <span className="font-semibold text-sm">Conversations</span>
              <button
                onClick={() => setMobileSidebarOpen(false)}
                className="p-1.5 rounded-lg hover:bg-secondary"
                aria-label="Close conversations"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-3">
              <ConversationSidebar
                conversations={conversations}
                activeId={conversationId}
                loading={conversationsLoading}
                onSelect={handleSelectConversation}
                onNewChat={handleNewChat}
              />
            </div>
          </aside>
        </div>
      )}
    </Layout>
  );
}
