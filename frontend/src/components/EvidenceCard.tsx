import type { Evidence } from "../api/types";
import Icon from "./Icon";
export default function EvidenceCard({ evidence }: { evidence: Evidence }) {
  const c = evidence.counterexample;
  return (
    <article className={`evidence ${evidence.verdict.toLowerCase()}`}>
      <div className="evidence-heading">
        <span>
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
        </span>
        <small>
          {evidence.score_delta > 0
            ? `+${evidence.score_delta} credibility`
            : evidence.score_delta < 0
              ? `${evidence.score_delta} credibility`
              : "No score change"}
        </small>
      </div>
      <p>{evidence.detail}</p>
      {c && (
        <div className="counterexample">
          <div>
            <small>COUNTEREXAMPLE</small>
            <code>{JSON.stringify(c.input)}</code>
          </div>
          <span>→</span>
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
