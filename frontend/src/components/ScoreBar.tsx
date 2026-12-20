import Icon from "./Icon";
export default function ScoreBar({
  score,
  tokens,
}: {
  score: number;
  tokens: number;
}) {
  return (
    <div className="score-bar">
      <div>
        <span className="score-icon">
          <Icon name="shield" />
        </span>
        <span>
          <small>CREDIBILITY</small>
          <strong>
            {score}
            <i> pts</i>
          </strong>
        </span>
      </div>
      <div>
        <span className="token-icon">◈</span>
        <span>
          <small>HINT TOKENS</small>
          <strong>
            {tokens}
            <i> remaining</i>
          </strong>
        </span>
      </div>
    </div>
  );
}
