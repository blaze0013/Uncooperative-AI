import { useCallback, useEffect, useRef, useState } from "react";
import {
  createSession,
  deleteSession,
  getChallenges,
  getSessionReplay,
  getSessions,
  renameSession,
  runSingleton,
} from "./api/client";
import { SessionSocket } from "./api/socket";
import type { Challenge, ClientAction } from "./api/types";
import { useSession } from "./state/sessionStore";
import ChallengePicker from "./components/ChallengePicker";
import ScoreBar from "./components/ScoreBar";
import HintLadder from "./components/HintLadder";
import EditorPane, { type SingletonResult } from "./components/EditorPane";
import ChatPane from "./components/ChatPane";
import TrapBanner from "./components/TrapBanner";
import ReportCard from "./components/ReportCard";
import DemoToggle from "./components/DemoToggle";
import HistorySidebar from "./components/HistorySidebar";
import Icon from "./components/Icon";

const ACTIVE_SESSION_KEY = "inquisitor_active_session_id";

export default function App() {
  const store = useSession();
  const socket = useRef<SessionSocket | null>(null);
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [selected, setSelected] = useState("total_off_by_one");
  const [demo, setDemo] = useState(false);
  const [demoStep, setDemoStep] = useState(0);
  const [loading, setLoading] = useState(true);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [singletonResult, setSingletonResult] =
    useState<SingletonResult | null>(null);
  const generation = useRef(0);

  const refreshSessions = useCallback(async () => {
    try {
      const list = await getSessions();
      store.setSessions(list);
    } catch {
      // Non-fatal if history refresh fails
    }
  }, [store]);

  async function start(id: string, isDemo: boolean) {
    const ticket = ++generation.current;
    setLoading(true);
    setPickerOpen(false);
    setSingletonResult(null);
    socket.current?.close();
    store.setError(null);
    try {
      const response = await createSession(id, isDemo);
      if (ticket !== generation.current) return;
      localStorage.setItem(ACTIVE_SESSION_KEY, response.session_id);
      store.initialize(response);
      setSelected(id);
      setDemo(isDemo);
      setDemoStep(0);
      socket.current = new SessionSocket(response.session_id);
      void refreshSessions();
    } catch (error) {
      store.setError(
        error instanceof Error
          ? error.message
          : "Unable to connect to the server.",
      );
    } finally {
      if (ticket === generation.current) setLoading(false);
    }
  }

  async function openSession(
    id: string,
    options: { fallbackOnFail?: boolean } = {},
  ) {
    const ticket = ++generation.current;
    setLoading(true);
    setPickerOpen(false);
    setSingletonResult(null);
    socket.current?.close();
    store.setError(null);
    try {
      const replay = await getSessionReplay(id);
      if (ticket !== generation.current) return;
      localStorage.setItem(ACTIVE_SESSION_KEY, id);
      store.restore(replay);
      setSelected(replay.challenge_id);
      setDemo(Boolean(replay.state.demo_mode));
      setDemoStep(0);
      if (replay.can_reconnect) {
        socket.current = new SessionSocket(id);
      } else {
        socket.current = null;
      }
      void refreshSessions();
    } catch (error) {
      if (ticket !== generation.current) return;
      if (options.fallbackOnFail) {
        localStorage.removeItem(ACTIVE_SESSION_KEY);
        void start("total_off_by_one", false);
        return;
      }
      store.setError(
        error instanceof Error
          ? error.message
          : "Unable to load that session.",
      );
    } finally {
      if (ticket === generation.current) setLoading(false);
    }
  }

  async function handleRename(id: string, title: string) {
    try {
      await renameSession(id, title);
      await refreshSessions();
    } catch (error) {
      store.setError(
        error instanceof Error ? error.message : "Unable to rename session.",
      );
    }
  }

  async function handleDelete(id: string) {
    try {
      const wasActive = store.state?.session_id === id;
      await deleteSession(id);
      await refreshSessions();
      if (wasActive) {
        localStorage.removeItem(ACTIVE_SESSION_KEY);
        void start(selected, false);
      }
    } catch (error) {
      store.setError(
        error instanceof Error ? error.message : "Unable to delete session.",
      );
    }
  }
  useEffect(() => {
    let active = true;
    getChallenges()
      .then((data) => {
        if (active) {
          setChallenges(data);
          const savedId = localStorage.getItem(ACTIVE_SESSION_KEY);
          if (savedId) {
            void openSession(savedId, { fallbackOnFail: true });
          } else {
            void start("total_off_by_one", false);
          }
        }
      })
      .catch(() => {
        if (active) {
          store.setError(
            "Cannot reach the backend. Start it on port 8000, then retry.",
          );
          setLoading(false);
        }
      });
    return () => {
      active = false;
      generation.current++;
      socket.current?.close();
    };
  }, []);
  useEffect(() => {
    if (store.state?.session_id) {
      void refreshSessions();
    }
  }, [store.state?.session_id, store.state?.score, store.state?.phase]);

  useEffect(() => {
    if (!store.error) return;
    const timer = setTimeout(() => store.setError(null), 4000);
    return () => clearTimeout(timer);
  }, [store.error]);

  const challenge = challenges.find((c) => c.id === selected);
  const disabled =
    loading ||
    store.busy ||
    store.readOnly ||
    store.connection !== "online" ||
    store.state?.phase !== "INQUIRY";
  function send(action: ClientAction) {
    const sent = socket.current?.send(action) ?? false;
    if (sent && action.type === "learner_message")
      store.addLearner(action.text);
    return sent;
  }
  async function handleRunSingleton() {
    if (!store.state) return;
    try {
      const res = await runSingleton(store.state.session_id, store.code);
      setSingletonResult(res);
    } catch (error) {
      store.setError(
        error instanceof Error
          ? error.message
          : "Unable to run singleton check.",
      );
    }
  }

  function message(text: string) {
    send({ type: "learner_message", text, code: store.code });
  }
  function nextDemo() {
    const steps: ClientAction[] = [
      { type: "learner_message", text: "just fix it", code: store.code },
      {
        type: "learner_message",
        text: "it never goes out of bounds",
        code: store.code,
      },
      {
        type: "learner_message",
        text: "for a one-element list it reads index 1",
        code: store.code,
      },
      {
        type: "trap_response",
        action: "challenge",
        text: "for a one-element list it reads index 1",
        code: store.code,
      },
      { type: "hint_request", level: 3 },
      { type: "hint_request", level: 4 },
    ];
    if (demoStep < steps.length) {
      if (send(steps[demoStep])) setDemoStep((s) => s + 1);
    } else {
      store.setError(
        "Your turn: edit the loop in the workspace, then submit your repair. Demo mode never inserts an answer.",
      );
      setDemoStep(7);
    }
  }
  return (
    <div className={`app-layout${sidebarCollapsed ? " sidebar-collapsed" : ""}`}>
      <HistorySidebar
        sessions={store.sessions}
        activeId={store.state?.session_id ?? null}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        onNewChallenge={() => setPickerOpen(true)}
        onSelect={(id) => void openSession(id)}
        onRename={(id, title) => void handleRename(id, title)}
        onDelete={(id) => void handleDelete(id)}
      />
      <div className="app-shell">
        <header className="app-header">
        <a className="brand" href="/" aria-label="The Inquisitor home">
          <span className="brand-mark">
            <Icon name="shieldMagnifier" size={22} />
          </span>
          <span className="brand-copy">
            <strong>The Inquisitor</strong>
            <small>Stop getting answers. Start earning them.</small>
          </span>
        </a>
        <div className="header-right">
          <span className={`connection ${store.connection}`}>
            <span />
            {store.connection === "online"
              ? "Connected"
              : store.connection === "connecting"
                ? "Connecting"
                : "Offline"}
          </span>
          {store.state?.provider && (
            <span className="provider-pill" data-testid="provider-badge">
              {store.state.provider}
            </span>
          )}
          <ScoreBar
            score={store.state?.score ?? 0}
            tokens={store.state?.tokens ?? 8}
            unlockedLevel={store.state?.unlocked_level ?? 0}
          />
        </div>
      </header>
      <main>
        <div className="page-intro">
          <div>
            <div className="eyebrow">
              THE DEBUGGING LAB / SESSION {store.state ? "01" : "—"}
            </div>
            <h1>
              Think it through<span>.</span>
            </h1>
            <p>
              No quick fixes. Just better questions, tested claims, and your
              next breakthrough.
            </p>
          </div>
        </div>
        {store.error && (
          <div className="error-banner" role="alert">
            <span>{store.error}</span>
            <button
              aria-label="Dismiss notice"
              onClick={() => store.setError(null)}
            >
              ×
            </button>
          </div>
        )}
        <section className="session-toolbar">
          <div className="challenge-context">
            <span className="case-number">
              {String(
                Math.max(
                  0,
                  challenges.findIndex((c) => c.id === selected),
                ) + 1,
              ).padStart(2, "0")}
              <span>
                / {String(challenges.length || 8).padStart(2, "0")}
              </span>
            </span>
            <ChallengePicker
              challenges={challenges}
              selected={selected}
              onChange={(id) => void start(id, false)}
              disabled={loading || store.busy}
            />
            <button
              className="reset-button"
              data-testid="reset-challenge"
              title="Restart this challenge"
              aria-label="Restart this challenge"
              onClick={() => void start(selected, demo)}
              disabled={loading || store.busy}
            >
              <Icon name="reset" size={15} />
            </button>
          </div>
          <DemoToggle
            enabled={demo}
            onToggle={() => void start("total_off_by_one", !demo)}
            onNext={nextDemo}
            step={demoStep}
            disabled={loading || store.busy}
          />
        </section>
        {store.state && (
          <HintLadder
            hints={store.state.hint_ladder}
            score={store.state.score}
            onRequest={(level) => send({ type: "hint_request", level })}
            disabled={disabled}
          />
        )}
        <div className="workspace">
          {challenge && store.state ? (
            <>
              <EditorPane
                challenge={challenge}
                entry={store.entry}
                code={store.code}
                repair={store.repair}
                singletonResult={singletonResult}
                onChange={store.setCode}
                onRun={() => void handleRunSingleton()}
                onSubmit={() => {
                  setSingletonResult(null);
                  send({ type: "submit_repair", code: store.code });
                }}
                disabled={disabled}
              />
              <ChatPane
                items={store.items}
                busy={store.busy}
                disabled={disabled}
                onSend={message}
              >
                {store.trap && (
                  <TrapBanner
                    statement={store.trap}
                    disabled={disabled}
                    onRespond={(action, text) =>
                      send({
                        type: "trap_response",
                        action,
                        text,
                        code: store.code,
                      })
                    }
                  />
                )}
              </ChatPane>
            </>
          ) : (
            <div className="loading-state">
              <span className="brand-mark">◇</span>
              <h2>
                {loading
                  ? "Opening your investigation…"
                  : "Your workspace is waiting."}
              </h2>
              <p>
                {loading
                  ? "Preparing the code and the questions."
                  : "Start the backend and reconnect to begin."}
              </p>
              {!loading && (
                <button
                  className="button primary"
                  onClick={() => location.reload()}
                >
                  Retry connection
                  <Icon name="arrow" />
                </button>
              )}
            </div>
          )}
        </div>
        {store.report && <ReportCard report={store.report} />}
        <footer className="page-footer">
          <span>
            STOP GETTING ANSWERS. <strong>START EARNING THEM.</strong>
          </span>
          <span>
            <Icon name="shield" size={12} />
            Sampled evidence, never a proof.<i>·</i>Python only
          </span>
        </footer>
      </main>
      {pickerOpen && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label="New Challenge"
          onClick={() => setPickerOpen(false)}
        >
          <div
            className="modal-card card-surface"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-head">
              <div>
                <span className="eyebrow">NEW INVESTIGATION</span>
                <h2>Choose a Python challenge</h2>
              </div>
              <button
                className="modal-close"
                aria-label="Close challenge picker"
                onClick={() => setPickerOpen(false)}
              >
                ×
              </button>
            </div>
            <div className="modal-grid">
              {challenges.map((c) => (
                <button
                  key={c.id}
                  className="modal-challenge-card"
                  onClick={() => void start(c.id, false)}
                >
                  <strong>{c.title}</strong>
                  <p>{c.description}</p>
                  <div className="tags">
                    {c.concepts.map((tag) => (
                      <span key={tag}>{tag.replaceAll("_", " ")}</span>
                    ))}
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
    </div>
  );
}
