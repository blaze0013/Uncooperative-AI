import type { Evidence } from "../api/types";
import Icon from "./Icon";

export default function EvidenceCard({
  evidence,
  isLatest = false,
}: {
  evidence: Evidence;
  isLatest?: boolean;
}) {
  const c = evidence.counterexample;
  return (
    <article
      className={`evidence card-animate ${evidence.verdict.toLowerCase()}${isLatest ? " newest" : ""}`}
      data-testid={`evidence-card-${evidence.verdict.toLowerCase()}`}
    >
      <div className="evidence-heading">
        <span className="evidence-verdict">
          <span className="verdict-icon">
            {evidence.verdict === "SUPPORTED" ? (
              <Icon name="check" size={12} />
            ) : evidence.verdict === "REFUTED" ? (
              "×"
            ) : (
              "?"
            )}
          </span>
          {evidence.verdict}
          {isLatest && (
            <span className="evidence-sparkle" aria-hidden="true">
              <Icon name="spark" size={12} />
            </span>
          )}
        </span>
        <span
          className={`score-badge ${evidence.repeated ? "neutral" : evidence.score_delta > 0 ? "pos" : evidence.score_delta < 0 ? "neg" : "neutral"}`}
        >
          {evidence.repeated
            ? "Already tested · no score change"
            : evidence.score_delta > 0
              ? `+${evidence.score_delta} credibility`
              : evidence.score_delta < 0
                ? `${evidence.score_delta} credibility`
                : "No score change"}
        </span>
      </div>
      <p>{evidence.detail}</p>
      {evidence.interpreted_as && (
        <div className="evidence-interpreted" data-testid="evidence-interpreted">
          <small>Interpreted as</small> {evidence.interpreted_as}
        </div>
      )}
      {c && (
        <div className="counterexample">
          <div>
            <small>COUNTEREXAMPLE</small>
            <code>{JSON.stringify(c.input)}</code>
          </div>
          <span className="ce-arrow">→</span>
          <code className="result">{c.error ?? JSON.stringify(c.output)}</code>
        </div>
      )}
      <footer>
        <Icon name="shield" size={12} />
        {evidence.cases_run} sampled{" "}
        {evidence.cases_run === 1 ? "case" : "cases"}
        {evidence.verdict === "SUPPORTED" ? " · not a proof" : ""}
        {evidence.repeated
          ? " · repeated claim"
          : evidence.verdict === "INCONCLUSIVE"
            ? " · No testable claim found"
            : ""}
      </footer>
    </article>
  );
}
