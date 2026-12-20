import Icon from "./Icon";

export default function ScoreBar({
  score,
  tokens,
  unlockedLevel,
}: {
  score: number;
  tokens: number;
  unlockedLevel: number;
}) {
  return (
    <div className="score-bar">
      <div className="stat-pill" data-testid="score-pill">
        <span className="pill-icon">
          <Icon name="shield" size={16} />
        </span>
        <span className="pill-copy">
          <small>Credibility</small>
          <strong>
            {score}
            <i> pts</i>
          </strong>
        </span>
      </div>
      <div className="stat-pill" data-testid="tokens-pill">
        <span className="pill-icon">
          <Icon name="spark" size={16} />
        </span>
        <span className="pill-copy">
          <small>Tokens</small>
          <strong>
            {tokens}
            <i> left</i>
          </strong>
        </span>
      </div>
      <div className="stat-pill" data-testid="hint-level-pill">
        <span className="pill-icon">
          <Icon name="book" size={16} />
        </span>
        <span className="pill-copy">
          <small>Hint Level</small>
          <strong>
            {unlockedLevel}
            <i> / 5</i>
          </strong>
        </span>
      </div>
    </div>
  );
}
