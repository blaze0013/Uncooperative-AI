import type { Hint } from "../api/types";
import Icon from "./Icon";

export default function HintLadder({
  hints,
  score,
  onRequest,
  disabled,
}: {
  hints: Hint[];
  score: number;
  onRequest: (level: number) => void;
  disabled: boolean;
}) {
  const unlockedLevel = hints.reduce(
    (max, h) => (h.status === "unlocked" && h.level > max ? h.level : max),
    0,
  );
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
          let statusLabel = "Locked";
          if (h.status === "unlocked") {
            statusLabel = "Unlocked";
          } else if (h.level === unlockedLevel + 1) {
            if (h.status === "available") {
              statusLabel = `Available · ${h.cost} ${h.cost === 1 ? "token" : "tokens"}`;
            } else if (score < h.min_score) {
              statusLabel = `Needs ${h.min_score} pts`;
            } else {
              statusLabel = `Needs ${h.cost} tokens`;
            }
          } else {
            statusLabel = `Unlock level ${h.level - 1} first`;
          }
          return (
            <button
              key={h.level}
              data-testid={`hint-step-${h.level}`}
              className={`hint-step ${h.status}`}
              disabled={disabled}
              onClick={() => onRequest(h.level)}
              title={tip}
              aria-label={`${h.level} ${h.name} ${statusLabel}`}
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
                <small>{statusLabel}</small>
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
