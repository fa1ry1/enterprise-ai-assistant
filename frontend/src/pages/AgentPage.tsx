import { useState, useRef, useEffect, useCallback } from 'react';
import Layout from '@/components/Layout';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import TypingIndicator from '@/components/TypingIndicator';
import { streamAgent } from '@/api/agent';
import type { ReasoningStep, AgentSourceCitation } from '@/types/agent';
import {
  Send,
  Bot,
  User,
  Cloud,
  Clock,
  Calculator,
  FileText,
  Brain,
  Wrench,
  CheckCircle,
  Sparkles,
  Loader2,
  Cpu,
} from 'lucide-react';

interface AgentInteraction {
  id: string;
  question: string;
  reasoning: ReasoningStep[];
  sources: AgentSourceCitation[];
  answer: string;
  isStreaming: boolean;
  error?: string;
}

interface ReasoningConfig {
  icon: typeof Brain;
  border: string;
  tint: string;
  label: string;
}

const REASONING_CONFIG: Record<string, ReasoningConfig> = {
  decision: { icon: Brain, border: 'border-l-indigo-500', tint: 'bg-indigo-500/5', label: 'Decision' },
  tool_call: { icon: Wrench, border: 'border-l-blue-500', tint: 'bg-blue-500/5', label: 'Tool Call' },
  tool_result: { icon: CheckCircle, border: 'border-l-green-500', tint: 'bg-green-500/5', label: 'Tool Result' },
  answer_generation: { icon: Sparkles, border: 'border-l-purple-500', tint: 'bg-purple-500/5', label: 'Answer Generation' },
};

const FALLBACK_REASONING_CONFIG: ReasoningConfig = {
  icon: Sparkles,
  border: 'border-l-muted-foreground',
  tint: 'bg-muted/30',
  label: 'Step',
};

const TOOL_LABELS: Record<string, string> = {
  get_weather: 'Weather',
  get_current_time: 'Time',
  calculate: 'Calculator',
  search_documents: 'RAG Search',
};

function formatArgs(args: Record<string, unknown> | null | undefined): string {
  if (!args) return '';
  const entries = Object.entries(args);
  if (entries.length === 0) return '';
  return entries.map(([k, v]) => `${k}: ${JSON.stringify(v)}`).join(', ');
}

const EXAMPLE_QUESTIONS = [
  { icon: Cloud, label: 'Weather', text: 'What is the weather in Tokyo?' },
  { icon: Clock, label: 'Time', text: 'What time is it now?' },
  { icon: Calculator, label: 'Math', text: 'Calculate sqrt(144) + 10 * 5' },
  { icon: FileText, label: 'RAG', text: 'What is in my documents?' },
];

function ReasoningStepCard({ step }: { step: ReasoningStep }) {
  const config = REASONING_CONFIG[step.reasoning_type] || FALLBACK_REASONING_CONFIG;
  const Icon = config.icon;
  const toolLabel = step.tool ? TOOL_LABELS[step.tool] || step.tool : null;
  const argsStr = formatArgs(step.args);

  return (
    <div
      className={`flex gap-3 rounded-lg border border-border border-l-4 ${config.border} ${config.tint} p-3`}
    >
      <div className="flex-shrink-0">
        <div className="w-7 h-7 rounded-lg bg-card border border-border flex items-center justify-center">
          <Icon className="w-4 h-4" />
        </div>
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex flex-wrap items-center gap-2 mb-1">
          <span className="text-xs font-semibold text-muted-foreground">Step {step.step}</span>
          <span className="text-[11px] px-1.5 py-0.5 rounded bg-secondary text-secondary-foreground font-medium">
            {config.label}
          </span>
          {toolLabel && (
            <span className="text-[11px] px-1.5 py-0.5 rounded bg-primary/10 text-primary font-mono">
              {toolLabel}
            </span>
          )}
          {step.iteration != null && (
            <span className="text-[11px] text-muted-foreground">iter {step.iteration}</span>
          )}
        </div>
        {step.content && (
          <p className="text-sm text-foreground/90 break-words whitespace-pre-wrap">{step.content}</p>
        )}
        {argsStr && (
          <p className="mt-1 text-xs text-muted-foreground font-mono break-all">{argsStr}</p>
        )}
      </div>
    </div>
  );
}

function AgentInteractionView({ interaction }: { interaction: AgentInteraction }) {
  const showAnswer =
    interaction.answer.length > 0 ||
    !interaction.isStreaming ||
    interaction.reasoning.some((s) => s.reasoning_type === 'answer_generation');

  return (
    <div className="space-y-4 animate-fade-in">
      {/* User question */}
      <div className="flex gap-3 justify-end">
        <div className="max-w-[80%] sm:max-w-[75%] rounded-2xl rounded-tr-sm gradient-bg text-white px-4 py-3">
          <p className="text-sm whitespace-pre-wrap leading-relaxed">{interaction.question}</p>
        </div>
        <div className="w-8 h-8 rounded-lg bg-secondary flex items-center justify-center flex-shrink-0">
          <User className="w-4 h-4" />
        </div>
      </div>

      {/* Reasoning timeline */}
      {interaction.reasoning.length > 0 && (
        <div className="rounded-xl bg-card border border-border card-shadow overflow-hidden">
          <div className="flex items-center justify-between px-4 py-2.5 border-b border-border bg-secondary/50">
            <div className="flex items-center gap-2">
              <Brain className="w-4 h-4 text-primary" />
              <span className="text-sm font-semibold">Agent Reasoning</span>
            </div>
            {interaction.isStreaming && (
              <span className="flex items-center gap-1.5 text-xs text-primary">
                <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
                thinking
              </span>
            )}
          </div>
          <div className="p-4 space-y-3">
            {interaction.reasoning.map((step, idx) => (
              <ReasoningStepCard key={idx} step={step} />
            ))}
          </div>
        </div>
      )}

      {/* Source citations */}
      {interaction.sources.length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4">
          <div className="flex items-center gap-1.5 mb-2">
            <FileText className="w-4 h-4 text-amber-600 dark:text-amber-400" />
            <span className="text-sm font-semibold text-amber-700 dark:text-amber-300">
              Sources ({interaction.sources.length})
            </span>
          </div>
          <div className="space-y-1.5">
            {interaction.sources.map((src, idx) => (
              <div
                key={idx}
                className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-amber-500/10 text-xs text-amber-800 dark:text-amber-200"
              >
                <span className="font-semibold">{idx + 1}.</span>
                <span className="font-medium">{src.document_name}</span>
                {src.page_number != null && (
                  <span className="text-amber-600 dark:text-amber-400">p.{src.page_number}</span>
                )}
                <span className="ml-auto text-amber-500 dark:text-amber-400">
                  {Math.round(src.score * 100)}% match
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Answer */}
      {showAnswer && (
        <div className="flex gap-3 justify-start">
          <div className="w-8 h-8 rounded-lg gradient-bg flex items-center justify-center text-white flex-shrink-0">
            <Bot className="w-4 h-4" />
          </div>
          <div className="max-w-[80%] sm:max-w-[75%] rounded-2xl rounded-tl-sm bg-card border border-border card-shadow px-4 py-3">
            {interaction.answer ? (
              <>
                <MarkdownRenderer content={interaction.answer} />
                {interaction.isStreaming && (
                  <span className="inline-block w-1.5 h-4 bg-primary rounded-full ml-0.5 animate-pulse align-middle" />
                )}
              </>
            ) : interaction.isStreaming ? (
              <div className="flex items-center gap-2 py-1">
                <TypingIndicator />
                <span className="text-xs text-muted-foreground">Preparing answer…</span>
              </div>
            ) : (
              <span className="text-sm text-muted-foreground italic">
                {interaction.error || 'No answer generated.'}
              </span>
            )}
          </div>
        </div>
      )}

      {/* Error */}
      {interaction.error && !interaction.isStreaming && !interaction.answer && (
        <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive">
          {interaction.error}
        </div>
      )}
    </div>
  );
}

export default function AgentPage() {
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const stickToBottom = useRef(true);

  const [interactions, setInteractions] = useState<AgentInteraction[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const scrollToBottom = useCallback(() => {
    if (!stickToBottom.current) return;
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [interactions, scrollToBottom]);

  const handleScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
    stickToBottom.current = nearBottom;
  };

  // Auto-resize the textarea up to a max height.
  useEffect(() => {
    const ta = inputRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = `${Math.min(ta.scrollHeight, 160)}px`;
  }, [input]);

  const handleSend = async (override?: string) => {
    const question = (override ?? input).trim();
    const authToken = localStorage.getItem('access_token');
    if (!question || loading || !authToken) return;

    setInput('');
    setError('');
    setLoading(true);
    stickToBottom.current = true;

    const interactionId = `int-${Date.now()}`;
    const newInteraction: AgentInteraction = {
      id: interactionId,
      question,
      reasoning: [],
      sources: [],
      answer: '',
      isStreaming: true,
    };

    setInteractions((prev) => [...prev, newInteraction]);

    try {
      const generator = streamAgent({ question }, authToken);

      for await (const event of generator) {
        switch (event.type) {
          case 'reasoning':
            setInteractions((prev) =>
              prev.map((i) =>
                i.id === interactionId
                  ? {
                      ...i,
                      reasoning: [
                        ...i.reasoning,
                        {
                          step: event.step || i.reasoning.length + 1,
                          reasoning_type: event.reasoning_type || 'unknown',
                          tool: event.tool,
                          args: event.args,
                          content: event.content || '',
                          iteration: event.iteration,
                          node: event.node,
                        },
                      ],
                    }
                  : i,
              ),
            );
            break;

          case 'sources':
            setInteractions((prev) =>
              prev.map((i) =>
                i.id === interactionId
                  ? { ...i, sources: event.sources || [] }
                  : i,
              ),
            );
            break;

          case 'token':
            setInteractions((prev) =>
              prev.map((i) =>
                i.id === interactionId
                  ? { ...i, answer: i.answer + (event.content || '') }
                  : i,
              ),
            );
            break;

          case 'done':
            setInteractions((prev) =>
              prev.map((i) =>
                i.id === interactionId ? { ...i, isStreaming: false } : i,
              ),
            );
            break;

          case 'error':
            setInteractions((prev) =>
              prev.map((i) =>
                i.id === interactionId
                  ? { ...i, isStreaming: false, error: event.message }
                  : i,
              ),
            );
            setError(event.message || 'Agent error');
            break;
        }
      }
    } catch (err) {
      setInteractions((prev) =>
        prev.map((i) =>
          i.id === interactionId
            ? { ...i, isStreaming: false, error: String(err) }
            : i,
        ),
      );
      setError(String(err));
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <Layout>
      <div className="flex h-full flex-col max-h-[calc(100vh-3.5rem)]">
        {/* Header */}
        <div className="shrink-0 px-4 sm:px-6 py-4 border-b border-border bg-card/50">
          <div className="mx-auto max-w-4xl flex items-start gap-3">
            <div className="w-10 h-10 rounded-xl gradient-bg flex items-center justify-center text-white flex-shrink-0">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold">AI Agent</h1>
              <p className="text-sm text-muted-foreground">
                Powered by LangGraph. The agent automatically decides whether to use tools
                (weather, time, calculator) or RAG (document search) and shows its reasoning
                step by step.
              </p>
            </div>
          </div>
        </div>

        {/* Scroll area */}
        <div ref={scrollRef} onScroll={handleScroll} className="flex-1 min-h-0 overflow-y-auto">
          <div className="mx-auto max-w-4xl px-4 sm:px-6 py-6">
            {interactions.length === 0 ? (
              <div className="flex flex-col items-center text-center py-10 animate-fade-in">
                <div className="w-16 h-16 rounded-2xl gradient-bg flex items-center justify-center text-white mb-5">
                  <Sparkles className="w-8 h-8" />
                </div>
                <h2 className="text-xl font-semibold mb-2">AI Agent Ready</h2>
                <p className="text-sm text-muted-foreground max-w-md mb-6">
                  Ask a question and watch the agent reason step by step.
                </p>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 w-full max-w-2xl">
                  {EXAMPLE_QUESTIONS.map((q) => (
                    <button
                      key={q.label}
                      onClick={() => handleSend(q.text)}
                      className="flex flex-col items-center gap-2 p-4 rounded-xl bg-card border border-border hover:border-primary/40 hover:shadow-sm transition-smooth"
                    >
                      <q.icon className="w-5 h-5 text-primary" />
                      <span className="text-sm font-medium">{q.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-8">
                {interactions.map((interaction) => (
                  <AgentInteractionView key={interaction.id} interaction={interaction} />
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Input area */}
        <div className="shrink-0 border-t border-border bg-card/50 glass">
          {error && (
            <div className="mx-auto max-w-4xl px-4 sm:px-6 pt-2">
              <div className="rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive">
                {error}
              </div>
            </div>
          )}
          <div className="mx-auto max-w-4xl px-4 sm:px-6 py-3">
            <div className="flex items-end gap-2 rounded-xl bg-input border border-border p-2">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask the agent anything..."
                rows={1}
                disabled={loading}
                className="flex-1 bg-transparent resize-none outline-none px-2 py-1.5 text-sm placeholder:text-muted-foreground disabled:opacity-60"
                style={{ maxHeight: 160 }}
              />
              <button
                onClick={() => handleSend()}
                disabled={loading || !input.trim()}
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
              The agent will show its reasoning process.{' '}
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
    </Layout>
  );
}
