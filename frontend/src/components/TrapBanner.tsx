import { useState } from "react";
import Icon from "./Icon";

export default function TrapBanner({
  statement,
  onRespond,
  disabled,
}: {
  statement: string;
  onRespond: (action: "agree" | "challenge" | "ignore", text: string) => void;
  disabled: boolean;
}) {
  const [evidence, setEvidence] = useState("");
  const [open, setOpen] = useState(false);
  return (
    <aside className="trap-banner card-animate" data-testid="trap-banner">
      <div className="eyebrow">
        <Icon name="shieldMagnifier" size={15} />
        QUESTION EVERYTHING · INCLUDING ME
      </div>
      <p>“{statement}”</p>
      {open && (
        <label className="trap-input">
          <span>Your counter-evidence</span>
          <input
            data-testid="trap-evidence-input"
            aria-label="Evidence against the assertion"
            value={evidence}
            maxLength={1000}
            onChange={(e) => setEvidence(e.target.value)}
            placeholder="Describe an input and what actually happens…"
          />
        </label>
      )}
      <div className="trap-actions">
        <button
          className="button primary"
          data-testid="trap-challenge"
          disabled={disabled || (open && !evidence.trim())}
          onClick={() =>
            open ? onRespond("challenge", evidence) : setOpen(true)
          }
        >
          {open ? "Test my evidence" : "Challenge with Evidence"}
          <Icon name="arrow" size={14} />
        </button>
        <button
          className="button secondary"
          data-testid="trap-agree"
          disabled={disabled}
          onClick={() => onRespond("agree", "")}
        >
          Agree
        </button>
        <button
          className="button secondary"
          data-testid="trap-ignore"
          disabled={disabled}
          onClick={() => onRespond("ignore", "")}
        >
          Ignore
        </button>
      </div>
    </aside>
  );
}
