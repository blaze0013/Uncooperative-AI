import { useEffect, useRef, useState } from "react";
import type { ChatItem } from "../state/sessionStore";
import EvidenceCard from "./EvidenceCard";
import Icon from "./Icon";

export default function ChatPane({
  items,
  busy,
  disabled,
  onSend,
  children,
}: {
  items: ChatItem[];
  busy: boolean;
  disabled: boolean;
  onSend: (text: string) => void;
  children: React.ReactNode;
}) {
  const [text, setText] = useState("");
  const bottom = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const pane = bottom.current?.parentElement;
    if (pane) pane.scrollTo({ top: pane.scrollHeight, behavior: "smooth" });
  }, [items, busy]);
  function submit() {
    if (text.trim() && !disabled) {
      onSend(text.trim());
      setText("");
    }
  }
  const lastIndex = items.length - 1;
  return (
    <section className="panel chat-panel card-surface">
      <div className="panel-heading">
        <div className="panel-title">
          <Icon name="shieldMagnifier" size={18} />
          <strong>The Inquisitor</strong>
        </div>
        <span className="live-label">
          <span className="tiny-dot" />
          Evidence over answers
        </span>
      </div>
      <div className="chat-scroll">
        <div className="session-divider">
          <span />
          INVESTIGATION OPENED
          <span />
        </div>
        {items.map((item, idx) => {
          const isLatest = idx === lastIndex;
          if (item.type === "learner")
            return (
              <div
                className={`chat-message learner card-animate${isLatest ? " newest" : ""}`}
                key={item.id}
              >
                <div className="message-meta">
                  YOU<span>HYPOTHESIS</span>
                </div>
                <p>{item.text}</p>
              </div>
            );
          const event = item.event;
          if (event.type === "evidence")
            return (
              <EvidenceCard
                key={item.id}
                evidence={event.payload}
                isLatest={isLatest}
              />
            );
          if (event.type === "ai_message")
            return (
              <div
                className={`chat-message ai card-animate${isLatest ? " newest" : ""}`}
                key={item.id}
              >
                <div className="message-meta">
                  <Icon name="shieldMagnifier" size={14} />
                  THE INQUISITOR
                  {event.payload.kind === "refusal" && (
                    <span>NO SHORTCUTS</span>
                  )}
                </div>
                <p>{event.payload.text}</p>
              </div>
            );
          if (event.type === "hint")
            return (
              <div
                className={`hint-message card-animate${isLatest ? " newest" : ""}`}
                key={item.id}
              >
                <div className="eyebrow">
                  <Icon name="spark" size={13} />
                  HINT {event.payload.level} ·{" "}
                  {event.payload.cost === 0
                    ? "ALREADY YOURS"
                    : `${event.payload.cost} TOKENS`}
                </div>
                <p>{event.payload.text}</p>
              </div>
            );
          if (event.type === "trap_result")
            return (
              <div
                className={`trap-result card-animate${isLatest ? " newest" : ""}`}
                key={item.id}
              >
                <strong>
                  {event.payload.outcome === "caught"
                    ? "Good. You questioned the tutor."
                    : event.payload.outcome === "fell_for"
                      ? "That assertion was a deliberate trap."
                      : "Assertion resolved."}
                  <span>
                    {event.payload.score_delta > 0 ? "+" : ""}
                    {event.payload.score_delta} pts
                  </span>
                </strong>
                <p>{event.payload.reveal}</p>
              </div>
            );
          return null;
        })}
        {children}
        {busy && (
          <div className="thinking">
            <span />
            <span />
            <span />
            Checking your evidence
          </div>
        )}
        <div ref={bottom} />
      </div>
      <div className="composer-wrap">
        <div className="composer">
          <textarea
            data-testid="hypothesis-input"
            aria-label="Your hypothesis"
            rows={2}
            maxLength={1000}
            placeholder="State a hypothesis. Back it with an input."
            value={text}
            disabled={disabled}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
          />
          <button
            data-testid="send-hypothesis"
            aria-label="Send hypothesis"
            onClick={submit}
            disabled={disabled || !text.trim()}
          >
            <Icon name="send" size={18} />
          </button>
        </div>
        <div className="composer-note">
          <span>
            Enter to send <i>·</i> Shift + Enter for a new line
          </span>
          <span>{text.length}/1000</span>
        </div>
      </div>
    </section>
  );
}
