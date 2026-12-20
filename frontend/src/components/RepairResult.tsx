import type { Repair } from "../api/types";
import Icon from "./Icon";
export default function RepairResult({ result }: { result: Repair }) {
  return (
    <div className={`repair-result ${result.passed ? "passed" : "failed"}`}>
      <strong>
        <Icon name={result.passed ? "check" : "code"} size={16} />
        {result.passed
          ? "Repair verified. Nicely reasoned."
          : "The repair needs another look."}
      </strong>
      <p>
        {result.passed
          ? "All hidden and regression checks passed."
          : `Failing categories: ${result.category_failures.join(", ").replaceAll("_", " ")}.`}
      </p>
      <small>{result.hint_question}</small>
    </div>
  );
}
