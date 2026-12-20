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
    <section className="hint-section">
      <div className="hint-label">
        <Icon name="spark" />
        <div>
          <strong>A little direction.</strong>
          <span>Earn your next hint.</span>
        </div>
      </div>
      <div className="hint-steps">
        {hints.map((h) => (
          <button
            key={h.level}
            className={`hint-step ${h.status}`}
            disabled={disabled}
            onClick={() => onRequest(h.level)}
            title={`${h.name}: score ${h.min_score}, ${h.cost} tokens. ${h.status}`}
          >
            <span className="hint-number">
              {h.status === "unlocked" ? (
                <Icon name="check" size={13} />
              ) : (
                h.level
              )}
            </span>
            <span>
              <strong>{h.name}</strong>
              <small>
                {h.status === "unlocked"
                  ? "Unlocked"
                  : `${h.min_score} pts · ${h.cost} ◈`}
              </small>
            </span>
            {h.status === "locked" && <Icon name="lock" size={12} />}
          </button>
        ))}
      </div>
    </section>
  );
}
