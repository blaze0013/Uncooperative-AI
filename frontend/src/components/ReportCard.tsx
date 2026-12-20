import { useEffect, useRef } from "react";
import type { Report } from "../api/types";
import Icon from "./Icon";

const SKILL_ORDER: Array<[string, string]> = [
  ["bounds", "Bounds"],
  ["termination", "Termination"],
  ["return_properties", "Return Properties"],
  ["edge_inputs", "Edge Inputs"],
];

export default function ReportCard({ report }: { report: Report }) {
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    ref.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, []);
  const hasSupported =
    report.evidence_backed !== undefined
      ? report.evidence_backed
      : report.claims.some((c) => c.verdict === "SUPPORTED") &&
        report.score > 0;
  const chips =
    report.keep_questioning ?? report.recommended_next.map((c) => c.title);
  return (
    <section
      ref={ref}
      className="report-card card-surface card-animate"
      data-testid="report-card"
    >
      <div className="eyebrow">
        <Icon name="shieldMagnifier" size={15} />
        YOUR INVESTIGATION, REVIEWED
      </div>
      <h2>{hasSupported ? "You earned the answer." : "Repair verified."}</h2>
      <p>
        {hasSupported
          ? "A snapshot of your reasoning, based on the evidence you tested."
          : "You solved it without a tested hypothesis, so there is little evidence to review."}
      </p>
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
        {SKILL_ORDER.map(([key, label]) => {
          const m = report.mastery[key] ?? {
            p_known: 0.3,
            observations: 0,
            label: "Not yet assessed",
          };
          const pct = m.observations ? Math.round(m.p_known * 100) : 0;
          return (
            <div className="mastery-item" key={key}>
              <div className="mastery-head">
                <strong>{label}</strong>
                <span>{m.label}</span>
              </div>
              <div className="mastery-track">
                <i style={{ width: `${pct}%` }} />
              </div>
            </div>
          );
        })}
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
        {chips.map((label) => (
          <span className="keep-questioning-chip" key={label}>
            {label}
          </span>
        ))}
      </div>
    </section>
  );
}
