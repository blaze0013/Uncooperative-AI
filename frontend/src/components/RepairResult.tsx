import type { Repair } from "../api/types";
import Icon from "./Icon";

export default function RepairResult({ result }: { result: Repair }) {
  const isSyntax = Boolean(
    result.syntax_error || result.syntax_error_line != null,
  );
  const failureText = isSyntax
    ? result.syntax_error_line != null
      ? `Your code has a syntax error on line ${result.syntax_error_line}.`
      : "Your code has a syntax error."
    : `Failing categories: ${result.category_failures.join(", ").replaceAll("_", " ")}.`;

  const evidenceBacked = result.evidence_backed !== false;
  const passHeading = evidenceBacked
    ? "Repair verified. Nicely reasoned."
    : "Repair verified.";
  const passBody = evidenceBacked
    ? "All hidden and regression checks passed."
    : "You solved it without a tested hypothesis, so there is little evidence to review.";

  return (
    <div className={`repair-result ${result.passed ? "passed" : "failed"}`}>
      <strong>
        <Icon name={result.passed ? "check" : "code"} size={16} />
        {result.passed ? passHeading : "The repair needs another look."}
      </strong>
      <p>{result.passed ? passBody : failureText}</p>
      {result.hint_question && <small>{result.hint_question}</small>}
    </div>
  );
}
