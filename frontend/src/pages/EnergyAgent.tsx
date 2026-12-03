import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  Bot,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  Clock3,
  Database,
  Lightbulb,
  LoaderCircle,
  MessageSquareText,
  RefreshCw,
  Sparkles,
  Trash2,
  UserRound,
} from "lucide-react";
import { PageIntro } from "../components/ui/Controls";
import { api, apiErrorMessage, type AgentChatResponse } from "../services/api";
import { useRemote } from "../hooks/useRemote";

const questions = [
  "What was the peak electricity demand?",
  "Which hours have unusually high demand?",
  "Explain the most significant detected anomaly.",
  "What happened during the longest anomaly event?",
  "How has solar generation changed?",
  "What energy efficiency improvements can be suggested from the available data?",
];

type ChatMessage =
  | {
      id: string;
      role: "user";
      content: string;
      createdAt: Date;
    }
  | {
      id: string;
      role: "agent";
      content: string;
      createdAt: Date;
      result: AgentChatResponse;
    };

const messageId = () =>
  globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;

const evidenceText = (evidence: unknown) => {
  if (typeof evidence === "string") return evidence;
  if (typeof evidence === "number" || typeof evidence === "boolean") return String(evidence);
  if (evidence && typeof evidence === "object") {
    return Object.entries(evidence as Record<string, unknown>)
      .map(([key, value]) => `${key.replace(/_/g, " ")}: ${String(value)}`)
      .join(" · ");
  }
  return "Supporting record";
};

export default function EnergyAgent() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string>();
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  const health = useRemote(() => api.agentHealth(), []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, sending]);

  const send = async (question = message) => {
    const content = question.trim();
    if (!content || sending) return;
    setError("");
    setMessage("");
    setMessages((current) => [
      ...current,
      { id: messageId(), role: "user", content, createdAt: new Date() },
    ]);
    setSending(true);
    try {
      const result = await api.agentChat({
        message: content,
        ...(conversationId ? { conversation_id: conversationId } : {}),
      });
      setConversationId(result.conversation_id);
      setMessages((current) => [
        ...current,
        {
          id: messageId(),
          role: "agent",
          content: result.answer,
          result: {
            ...result,
            evidence: Array.isArray(result.evidence) ? result.evidence : [],
            data: result.data && typeof result.data === "object" ? result.data : {},
          },
          createdAt: new Date(),
        },
      ]);
    } catch (reason) {
      setError(apiErrorMessage(reason));
    } finally {
      setSending(false);
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void send();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void send();
    }
  };

  const clearConversation = () => {
    setMessages([]);
    setConversationId(undefined);
    setMessage("");
    setError("");
  };

  const agentMessages = messages.filter(
    (item): item is Extract<ChatMessage, { role: "agent" }> => item.role === "agent",
  );
  const latestResult = agentMessages[agentMessages.length - 1]?.result;
  const initialized =
  health.data?.initialized === true ||
  health.data?.status === "healthy" ||
  health.data?.langgraph === "configured";
  const provider = health.data?.provider || latestResult?.provider;

  return (
    <div className="page-stack">
      <PageIntro
        title="Ask questions across the energy dataset"
        description="The Energy Agent uses the backend LangGraph workflow to retrieve evidence, run analytics and investigate anomalies."
        action={
          <div className="flex items-center gap-2">
            <span
              className={`agent-status-badge ${
                initialized ? "agent-status-online" : "agent-status-offline"
              }`}
            >
              <span />
              {health.loading
                ? "Checking agent"
                : initialized
                  ? "Agent ready"
                  : "Agent unavailable"}
            </span>
            <button
              className="button-secondary"
              onClick={clearConversation}
              disabled={!messages.length && !conversationId}
            >
              <Trash2 size={14} /> Clear
            </button>
          </div>
        }
      />

      <div className="agent-layout">
        <section className="agent-chat">
          <div className="agent-chat-header">
            <div className="agent-avatar">
              <Bot size={21} />
            </div>
            <div>
              <h3>FacilityOps Energy Agent</h3>
              <p>
                {health.error
                  ? "Health endpoint unavailable"
                  : initialized
                    ? `${provider || "Rule-based"} provider · LangGraph initialized`
                    : "Waiting for the LangGraph backend"}
              </p>
            </div>
            <button
              className="ml-auto icon-button"
              onClick={health.refresh}
              aria-label="Refresh agent health"
              disabled={health.loading}
            >
              <RefreshCw size={15} className={health.loading ? "animate-spin" : ""} />
            </button>
          </div>

          <div className="agent-conversation agent-conversation-live">
            {!messages.length && (
              <div className="agent-welcome">
                <BrainCircuit size={30} />
                <h3>Investigate real grid energy data</h3>
                <p>
                  Answers come from the connected backend. Evidence and provider details are shown
                  with each response, including when the rule-based fallback is used.
                </p>
                <div className="suggestion-grid">
                  {questions.map((question) => (
                    <button key={question} onClick={() => void send(question)} disabled={sending}>
                      <MessageSquareText size={15} />
                      {question}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((item) => (
              <article
                className={`chat-message ${
                  item.role === "user" ? "chat-message-user" : "chat-message-agent"
                }`}
                key={item.id}
              >
                <div className="chat-message-icon">
                  {item.role === "user" ? <UserRound size={15} /> : <Bot size={15} />}
                </div>
                <div className="chat-message-body">
                  <div className="chat-message-meta">
                    <strong>{item.role === "user" ? "Operator" : "Energy Agent"}</strong>
                    <span>
                      {item.createdAt.toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </span>
                    {item.role === "agent" && (
                      <>
                        <span className="agent-provider">{item.result.provider}</span>
                        <span className="agent-intent">{item.result.intent}</span>
                      </>
                    )}
                  </div>
                  <p>{item.content}</p>
                  {item.role === "agent" && item.result.evidence.length > 0 && (
                    <details className="evidence-panel">
                      <summary>
                        <Database size={14} />
                        Supporting evidence ({item.result.evidence.length})
                        <ChevronDown size={14} />
                      </summary>
                      <div>
                        {item.result.evidence.map((evidence, index) => (
                          <p key={`${item.id}-evidence-${index}`}>{evidenceText(evidence)}</p>
                        ))}
                      </div>
                    </details>
                  )}
                  {item.role === "agent" && Object.keys(item.result.data).length > 0 && (
                    <details className="evidence-panel data-panel">
                      <summary>
                        <Sparkles size={14} />
                        Structured analysis
                        <ChevronDown size={14} />
                      </summary>
                      <pre>{JSON.stringify(item.result.data, null, 2)}</pre>
                    </details>
                  )}
                </div>
              </article>
            ))}

            {sending && (
              <div className="agent-typing">
                <LoaderCircle size={17} className="animate-spin" />
                <span>The Energy Agent is retrieving and analysing data…</span>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form className="composer-wrap" onSubmit={submit}>
            {error && <div className="composer-error">{error}</div>}
            <div className="composer">
              <textarea
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about demand, renewable generation, anomalies or events…"
                rows={2}
                maxLength={2000}
                disabled={sending}
              />
              <button
                type="submit"
                aria-label="Send question"
                disabled={!message.trim() || sending}
              >
                {sending ? (
                  <LoaderCircle size={18} className="animate-spin" />
                ) : (
                  <ArrowUp size={18} />
                )}
              </button>
            </div>
            <p>Enter to send · Shift + Enter for a new line · Measurements are reported in MW</p>
          </form>
        </section>

        <aside className="agent-side">
          <article className="panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">Agent status</p>
                <h3>LangGraph runtime</h3>
              </div>
              <Sparkles size={18} className="text-[#ff6b35]" />
            </div>
            <div className="space-y-3">
              <div className="capability-row">
                <CheckCircle2 size={16} />
                <span>Graph initialized</span>
                <span>{initialized ? "Ready" : "Unavailable"}</span>
              </div>
              <div className="capability-row">
                <Lightbulb size={16} />
                <span>Response provider</span>
                <span>{provider || "Not reported"}</span>
              </div>
              <div className="capability-row">
                <Database size={16} />
                <span>Conversation</span>
                <span>{conversationId ? "Active" : "New"}</span>
              </div>
            </div>
            {health.error && <p className="agent-health-error">{health.error}</p>}
          </article>

          <article className="panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">Latest analysis</p>
                <h3>Response context</h3>
              </div>
              <Lightbulb size={18} className="text-amber-500" />
            </div>
            {latestResult ? (
              <div className="agent-context">
                <div>
                  <span>Intent</span>
                  <strong>{latestResult.intent.replace(/_/g, " ")}</strong>
                </div>
                <div>
                  <span>Evidence records</span>
                  <strong>{latestResult.evidence.length}</strong>
                </div>
                <div>
                  <span>Provider</span>
                  <strong>{latestResult.provider}</strong>
                </div>
              </div>
            ) : (
              <p className="text-sm leading-6 text-slate-500">
                Intent, evidence count and provider details will appear after the first backend
                response.
              </p>
            )}
          </article>

          <article className="panel">
            <div className="panel-heading !mb-3">
              <div>
                <p className="kicker">Conversation trail</p>
                <h3>Agent activity</h3>
              </div>
              <Clock3 size={18} className="text-slate-400" />
            </div>
            {agentMessages.length ? (
              <div className="activity-list">
                {agentMessages
                  .slice()
                  .reverse()
                  .slice(0, 5)
                  .map((item) => (
                    <div key={`activity-${item.id}`}>
                      <span />
                      <p>{item.result.intent.replace(/_/g, " ")}</p>
                      <time>
                        {item.createdAt.toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </time>
                    </div>
                  ))}
              </div>
            ) : (
              <p className="text-sm leading-6 text-slate-500">
                Successful agent responses in this conversation will appear here.
              </p>
            )}
          </article>
        </aside>
      </div>
    </div>
  );
}
