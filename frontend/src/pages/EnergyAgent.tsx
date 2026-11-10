import { useState } from "react";
import {
  ArrowUp,
  Bot,
  BrainCircuit,
  CheckCircle2,
  Clock3,
  Lightbulb,
  LockKeyhole,
  MessageSquareText,
  Sparkles,
} from "lucide-react";
import { PageIntro } from "../components/ui/Controls";

const questions = [
  "Why was energy demand unusually high?",
  "Which anomaly events need investigation?",
  "Summarise energy performance for a selected period.",
  "What efficiency improvements could be considered?",
];

export default function EnergyAgent() {
  const [message, setMessage] = useState("");
  const [notice, setNotice] = useState("");
  const submit = () => {
    if (!message.trim()) return;
    setNotice("No Energy Agent API is configured. Your question was not sent or stored.");
  };
  return (
    <div className="page-stack">
      <PageIntro
        title="A workspace for energy intelligence"
        description="The interface is ready for a future conversational agent endpoint. Current analytics remain available elsewhere in FacilityOps."
        action={
          <span className="planned-badge !px-3 !py-2">
            <LockKeyhole size={13} /> Integration pending
          </span>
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
              <p>Backend integration not configured</p>
            </div>
            <span className="ml-auto flex items-center gap-2 text-xs font-medium text-slate-500">
              <span className="size-2 rounded-full bg-slate-300" />
              Offline
            </span>
          </div>
          <div className="agent-conversation">
            <div className="agent-welcome">
              <BrainCircuit size={30} />
              <h3>Ask questions across your energy data</h3>
              <p>
                Once connected, the agent will interpret readings, anomalies and grouped events
                using your existing analytics pipeline.
              </p>
            </div>
            <div className="suggestion-grid">
              {questions.map((question) => (
                <button
                  key={question}
                  onClick={() => {
                    setMessage(question);
                    setNotice("");
                  }}
                >
                  <MessageSquareText size={15} />
                  {question}
                </button>
              ))}
            </div>
          </div>
          <div className="composer-wrap">
            {notice && <p className="composer-notice">{notice}</p>}
            <div className="composer">
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Ask the Energy Agent about demand, anomalies or efficiency…"
                rows={2}
              />
              <button onClick={submit} aria-label="Send question">
                <ArrowUp size={18} />
              </button>
            </div>
            <p>Questions are not sent until an Energy Agent API endpoint is connected.</p>
          </div>
        </section>
        <aside className="agent-side">
          <article className="panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">Insight stream</p>
                <h3>AI insights</h3>
              </div>
              <Sparkles size={18} className="text-[#ff6b35]" />
            </div>
            <div className="agent-placeholder">
              <LockKeyhole size={20} />
              <p>Awaiting agent-generated explanations. No synthetic insights are displayed.</p>
            </div>
          </article>
          <article className="panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">Recommendation engine</p>
                <h3>Efficiency actions</h3>
              </div>
              <Lightbulb size={18} className="text-amber-500" />
            </div>
            <div className="space-y-3">
              {[
                "Evidence-linked recommendation",
                "Expected operational impact",
                "Operator review & status",
              ].map((item) => (
                <div className="capability-row" key={item}>
                  <CheckCircle2 size={16} />
                  <span>{item}</span>
                  <span>Planned</span>
                </div>
              ))}
            </div>
          </article>
          <article className="panel">
            <div className="panel-heading !mb-3">
              <div>
                <p className="kicker">Audit trail</p>
                <h3>Agent activity</h3>
              </div>
              <Clock3 size={18} className="text-slate-400" />
            </div>
            <p className="text-sm leading-6 text-slate-500">
              No activity yet. Future agent runs and operator conversations will appear here when a
              backend endpoint is available.
            </p>
          </article>
        </aside>
      </div>
    </div>
  );
}
