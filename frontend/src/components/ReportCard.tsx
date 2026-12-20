import type { Report } from "../api/types";
import Icon from "./Icon";
export default function ReportCard({
  report,
  onNext,
}: {
  report: Report;
  onNext: (id: string) => void;
}) {
  return (
    <section className="report-card">
      <div className="eyebrow">
        <Icon name="shield" size={15} />
        YOUR INVESTIGATION, REVIEWED
      </div>
      <h2>You earned the answer.</h2>
      <p>A snapshot of your reasoning, based on the evidence you tested.</p>
      <div className="report-stats">
        <div>
          <strong>{report.score}</strong>
          <span>credibility</span>
        </div>
        <div>
          <strong>{report.tokens_spent}</strong>
          <span>tokens spent</span>
        </div>
        <div>
          <strong>{report.claims.length}</strong>
          <span>claims tested</span>
        </div>
      </div>
      <div className="mastery-grid">
        {Object.entries(report.mastery).map(([concept, m]) => (
          <div key={concept}>
            <div>
              <strong>{concept.replaceAll("_", " ")}</strong>
              <span>{m.label}</span>
            </div>
            <div className="mastery-track">
              <i
                style={{ width: `${m.observations ? m.p_known * 100 : 0}%` }}
              />
            </div>
          </div>
        ))}
      </div>
      <details>
        <summary>Review the claims log ({report.claims.length})</summary>
        {report.claims.map((c, i) => (
          <div className="report-claim" key={i}>
            <span>{c.claim?.claim_text ?? "Unclear claim"}</span>
            <small>{c.verdict}</small>
          </div>
        ))}
      </details>
      <div className="next-challenges">
        <span className="eyebrow">KEEP QUESTIONING</span>
        {report.recommended_next.map((c) => (
          <button onClick={() => onNext(c.id)} key={c.id}>
            {c.title}
            <Icon name="arrow" size={15} />
          </button>
        ))}
      </div>
    </section>
  );
}
