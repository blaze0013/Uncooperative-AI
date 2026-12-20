import Editor from "@monaco-editor/react";
import type { Challenge } from "../api/types";
import Icon from "./Icon";
export default function EditorPane({
  challenge,
  entry,
  code,
  onChange,
  onRun,
  onSubmit,
  disabled,
}: {
  challenge: Challenge;
  entry: string;
  code: string;
  onChange: (code: string) => void;
  onRun: () => void;
  onSubmit: () => void;
  disabled: boolean;
}) {
  return (
    <section className="panel editor-panel">
      <div className="panel-heading">
        <div>
          <Icon name="code" />
          <strong>The code</strong>
          <span className="subtle">Make your case.</span>
        </div>
        <span className="language-dot">Python 3</span>
      </div>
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
      <div className="file-tab">
        <span>
          <span className="python-mark">Py</span>
          {entry}.py <i>●</i>
        </span>
        <small>YOUR WORKSPACE</small>
      </div>
      <div className="monaco-wrap">
        <Editor
          height="100%"
          language="python"
          theme="vs-dark"
          value={code}
          onChange={(value) => onChange(value ?? "")}
          loading={
            <div className="editor-loading">Loading your workspace…</div>
          }
          beforeMount={(monaco) =>
            monaco.editor.defineTheme("inquisitor", {
              base: "vs-dark",
              inherit: true,
              rules: [],
              colors: {
                "editor.background": "#15181b",
                "editorLineNumber.foreground": "#4d555d",
                "editor.lineHighlightBackground": "#1a1e22",
                "editor.selectionBackground": "#3b3930",
              },
            })
          }
          onMount={(_, monaco) => monaco.editor.setTheme("inquisitor")}
          options={{
            fontSize: 14,
            lineHeight: 25,
            fontFamily: 'Consolas, "Courier New", monospace',
            minimap: { enabled: false },
            padding: { top: 23 },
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
      <div className="editor-footer">
        <span>
          <span className="tiny-dot" />
          Changes stay in your workspace
        </span>
        <div>
          <button
            className="button ghost"
            onClick={onRun}
            disabled={disabled}
            title="Test whether the current code handles a singleton input without an exception"
          >
            <Icon name="play" size={14} />
            Test singleton
          </button>
          <button
            className="button primary"
            onClick={onSubmit}
            disabled={disabled}
          >
            Submit repair
            <Icon name="arrow" size={16} />
          </button>
        </div>
      </div>
    </section>
  );
}
