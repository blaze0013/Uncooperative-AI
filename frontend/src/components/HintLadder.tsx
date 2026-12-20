import type { Hint } from "../api/types";
import Icon from "./Icon";

export default function HintLadder({
  hints,
  onRequest,
  disabled,
}: {
  hints: Hint[];
  onRequest: (level: number) => void;
  disabled: boolean;
}) {
  return (
    <section className="hint-section card-surface" aria-label="Hint ladder">
      <div className="hint-label">
        <span className="hint-label-icon">
          <Icon name="spark" size={16} />
        </span>
        <div>
          <strong>Hint Ladder</strong>
          <span>Earn credibility, unlock direction in order.</span>
        </div>
      </div>
      <div className="hint-steps">
        {hints.map((h) => {
          const tip =
            h.status === "unlocked"
              ? `${h.name}: Unlocked (click to review)`
              : `${h.name}: Requires score ${h.min_score} · Costs ${h.cost} token${h.cost === 1 ? "" : "s"}`;
          return (
            <button
              key={h.level}
              data-testid={`hint-step-${h.level}`}
              className={`hint-step ${h.status}`}
              disabled={disabled}
              onClick={() => onRequest(h.level)}
              title={tip}
              aria-label={`${h.level} ${h.name} ${h.status === "unlocked" ? "Unlocked" : `Locked, ${h.min_score} pts, ${h.cost} tokens`}`}
            >
              <span className="hint-circle">
                {h.status === "unlocked" ? (
                  <Icon name="check" size={14} />
                ) : (
                  <Icon name="lock" size={13} />
                )}
              </span>
              <span className="hint-meta">
                <strong>{h.name}</strong>
                <small>{h.status === "unlocked" ? "Unlocked" : "Locked"}</small>
              </span>
              <span className="hint-tooltip" role="tooltip">
                {h.min_score} pts · {h.cost} {h.cost === 1 ? "token" : "tokens"}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
