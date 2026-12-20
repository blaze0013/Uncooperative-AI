import Editor from "@monaco-editor/react";
import type { Challenge, Json, Repair } from "../api/types";
import Icon from "./Icon";

export interface SingletonResult {
  input: Json;
  output: Json;
  error: string | null;
}

export default function EditorPane({
  challenge,
  entry,
  code,
  repair,
  singletonResult,
  onChange,
  onRun,
  onSubmit,
  disabled,
}: {
  challenge: Challenge;
  entry: string;
  code: string;
  repair: Repair | null;
  singletonResult: SingletonResult | null;
  onChange: (code: string) => void;
  onRun: () => void;
  onSubmit: () => void;
  disabled: boolean;
}) {
  return (
    <section className="panel editor-panel card-surface">
      <div className="editor-topbar">
        <div className="editor-dots" aria-hidden="true">
          <span className="dot red" />
          <span className="dot amber" />
          <span className="dot green" />
        </div>
        <span className="filename-chip" title={`Entry function: ${entry}()`}>
          <Icon name="code" size={13} />
          repair.py
        </span>
        <span className="language-pill">PYTHON 3</span>
      </div>
      <div className="editor-body">
        <div className="challenge-brief">
          <span className="eyebrow">THE OBJECTIVE</span>
          <p>{challenge.description}</p>
          <div className="tags">
            {challenge.concepts.map((c) => (
              <span key={c}>{c.replaceAll("_", " ")}</span>
            ))}
            <span>
              {challenge.difficulty === 1 ? "Foundations" : "Intermediate"}
            </span>
          </div>
        </div>
        <div className="monaco-wrap">
          <Editor
            height="100%"
            language="python"
            theme="inquisitor-cream"
            value={code}
            onChange={(value) => onChange(value ?? "")}
            loading={
              <div className="editor-loading">Loading your workspace…</div>
            }
            beforeMount={(monaco) =>
              monaco.editor.defineTheme("inquisitor-cream", {
                base: "vs",
                inherit: true,
                rules: [
                  { token: "keyword", foreground: "C2410C", fontStyle: "bold" },
                  { token: "string", foreground: "15803D" },
                  { token: "number", foreground: "B45309" },
                  {
                    token: "comment",
                    foreground: "8C827A",
                    fontStyle: "italic",
                  },
                ],
                colors: {
                  "editor.background": "#FFFDF9",
                  "editor.foreground": "#2B2623",
                  "editorLineNumber.foreground": "#B3A89E",
                  "editorLineNumber.activeForeground": "#F97316",
                  "editor.lineHighlightBackground": "#FBF4EA",
                  "editor.selectionBackground": "#FDE6CE",
                  "editorCursor.foreground": "#F97316",
                },
              })
            }
            onMount={(_, monaco) => monaco.editor.setTheme("inquisitor-cream")}
            options={{
              fontSize: 13.5,
              lineHeight: 24,
              fontFamily:
                '"JetBrains Mono", Consolas, "Courier New", monospace',
              minimap: { enabled: false },
              padding: { top: 18, bottom: 12 },
              scrollBeyondLastLine: false,
              automaticLayout: true,
              tabSize: 4,
              renderLineHighlight: "line",
              overviewRulerLanes: 0,
              hideCursorInOverviewRuler: true,
              wordWrap: "on",
            }}
          />
        </div>
        <div className="console-box" data-testid="editor-console">
          <div className="console-header">
            <span>
              <Icon name="terminal" size={13} />
              CONSOLE
            </span>
            <small>
              {repair
                ? repair.passed
                  ? "ALL CHECKS PASSED"
                  : "CHECK FAILED"
                : `Entry: ${entry}()`}
            </small>
          </div>
          {repair ? (
            <div
              className={`repair-result ${repair.passed ? "passed" : "failed"}`}
            >
              <strong>
                {repair.passed
                  ? "Repair verified. Nicely reasoned."
                  : "The repair needs another look."}
              </strong>
              <p>
                {repair.passed
                  ? "All hidden and regression checks passed."
                  : `Failing categories: ${repair.category_failures.join(", ").replaceAll("_", " ")}.`}
              </p>
              <small>{repair.hint_question}</small>
            </div>
          ) : singletonResult ? (
            <div
              className={`repair-result ${singletonResult.error ? "failed" : "passed"}`}
              data-testid="singleton-console-result"
            >
              <strong>
                Singleton run: {entry}({JSON.stringify(singletonResult.input)})
              </strong>
              <p>
                {singletonResult.error
                  ? `Raised ${singletonResult.error}`
                  : `Returned ${JSON.stringify(singletonResult.output)}`}
              </p>
            </div>
          ) : (
            <p className="console-idle">
              Edit <code>{entry}()</code> above, test a singleton claim, or
              click <strong>Submit Repair</strong> to run hidden + regression
              checks.
            </p>
          )}
        </div>
      </div>
      <div className="editor-footer">
        <span>
          <span className="tiny-dot" />
          Changes stay in your workspace
        </span>
        <div className="editor-actions">
          <button
            className="button ghost"
            data-testid="test-singleton"
            onClick={onRun}
            disabled={disabled}
            title="Test whether the current code handles a singleton input without an exception"
          >
            <Icon name="play" size={14} />
            Test singleton
          </button>
          <button
            className="button primary"
            data-testid="submit-repair"
            onClick={onSubmit}
            disabled={disabled}
          >
            Submit Repair
            <Icon name="arrow" size={16} />
          </button>
        </div>
      </div>
    </section>
  );
}
