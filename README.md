# The Inquisitor

**Stop getting answers. Start earning them.** A Python debugging tutor that turns hypotheses into bounded execution checks, asks questions instead of handing out repairs, and rewards evidence-backed reasoning.

## Run locally

Requires Python 3.11+ and Node.js 20+. Dependencies are pinned. Install once; the default MockLLM and locally bundled Monaco work without a network connection afterward.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
cd frontend
npm ci
cd ..
```

Open two terminals in the project root:

```powershell
# Terminal 1
.\scripts\dev-backend.ps1
# Terminal 2
.\scripts\dev-frontend.ps1
```

Open **http://localhost:5173**. The backend listens on 8000. Use `localhost`, matching the configured WebSocket origin. No API key is needed.

On macOS/Linux, activate `.venv` after installing the requirements, then use `make dev-backend` and `make dev-frontend`. The equivalent backend command is `python -m uvicorn app.main:app --app-dir backend --reload --port 8000`; the frontend command is `cd frontend && npm run dev`.

## Three-minute demo

1. Enable **Demo mode**. It starts a fresh **Sum of a list** session with MockLLM. Levels 1–2 are explicitly granted for this demonstration; all eight tokens remain.
2. Click **Play next step**. The direct-fix request receives a refusal and a question about visited indexes.
3. Next: “it never goes out of bounds” is REFUTED by `[7]` raising `IndexError`. The score floors at zero.
4. Next: the singleton index claim is SUPPORTED. Score becomes 15 and the false tutor assertion appears.
5. Next: evidence-backed pushback catches the trap. Score becomes 30.
6. Next: hint 3 costs two tokens (8 → 6). Next again: hint 4 is denied because it requires score 40.
7. Submit the unchanged code to show failure categories. Edit the loop yourself and submit the repair. Passing hidden and regression checks opens the debrief and report card.

The stepper never inserts a repair or downloads the reference solution. In a normal session, state claims in the chat, request hints in order, and use **Challenge with evidence** to type counter-evidence. **Test singleton** checks the explicit claim that the current code handles a singleton without an exception; it follows the same scoring rules as chat.

## Verification

```powershell
.\scripts\test.ps1
.\.venv\Scripts\python.exe scripts/eval.py
# With both servers running, and Microsoft Edge installed:
cd frontend
npx playwright test
```

`make test` runs pytest and the production frontend build (115 backend tests). The browser suite (3 Playwright tests) exercises the real Monaco editor, WebSocket demo, hidden-test failure/success, secret-free received frames, normal hint denial, challenge switching, narrow-screen overflow, and session history replay. It saves screenshots under `.artifacts/` and retains traces on failure. To use another browser, change `channel` in `frontend/playwright.config.ts` or install Playwright Chromium and remove that setting.

The reviewed evaluation corpus contains **40 claims**, **24 adversarial leak replies**, and **8 challenges**. `scripts/eval.py` computes all three metrics from fresh executions and exits nonzero if the acceptance thresholds fail. These are curated prototype measurements, not general accuracy guarantees.

## Configuration

Copy `.env.example` to `.env` in the root when changing settings. Never commit real credentials.

| Variable | Default / use |
|---|---|
| `LLM_PROVIDER` | `mock` (default); alternatives `groq`, `gemini`, `chain`, `anthropic`, `openai` |
| `LLM_API_KEY` | Empty; used for `anthropic` / `openai` single-provider modes |
| `LLM_MODEL` | Provider model identifier for `anthropic` / `openai` |
| `LLM_BASE_URL` | Optional API base ending in `/v1` for `anthropic` / `openai` |
| `GROQ_API_KEY` | API key for `groq` or `chain` |
| `GROQ_MODEL` | Required model name when `groq` is selected or configured in `chain` |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` |
| `GEMINI_API_KEY` | API key for `gemini` or `chain` |
| `GEMINI_MODEL` | Required model name when `gemini` is selected or configured in `chain` |
| `GEMINI_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| `LLM_TIMEOUT_SECONDS` | `8` (per-call timeout for live providers) |
| `START_TOKENS` | `8` |
| `FRONTEND_ORIGIN` | `http://localhost:5173` |
| `DATABASE_PATH` | `inquisitor.db`; `:memory:` in tests |

Live providers are optional and **MockLLM is the default**. When `LLM_PROVIDER=chain`, `ChainLLM` calls **Groq → Gemini → MockLLM** in order (if only one of Groq or Gemini is configured, it runs that provider → MockLLM and logs a warning). On timeout, HTTP 401/403/429/5xx, network error, or invalid JSON after one retry with a stricter JSON-only prompt, it falls back down the chain and surfaces one non-sensitive toast if it drops to the offline tutor. Demo sessions always use MockLLM. Real-provider extraction is schema validated; failures become INCONCLUSIVE. Provider text failures fall back to a safe question. Run `.\scripts\check-llm.ps1` to verify configured providers in `.env`.

## Architecture & UI

React 18, TypeScript, Tailwind, Monaco, and Zustand form the client. The UI uses a warm cream (`#FBF7F0`) and orange (`#F97316`) theme with Inter and JetBrains Mono typography, a top bar with live Credibility / Tokens / Hint Level pills, a cream-themed Monaco editor with a Console box, a 5-step circular Hint Ladder, a 4-bar Report Card, and a collapsible 260px left History Sidebar (`TODAY` / `YESTERDAY` / `EARLIER` grouping, search, rename/delete menu, and session stats).

FastAPI owns sessions and all decisions. REST creates, lists, replays, renames, and deletes sessions (`GET /api/sessions`, `GET /api/sessions/{id}/replay`, `PATCH /api/sessions/{id}`, `DELETE /api/sessions/{id}`) and exposes public snapshots/reports; WebSocket events carry client sequences and state versions. Server envelopes are `{type, seq, state_version, payload}`. The client accepts only increasing server sequences, serializes actions, and reconnects with an event cursor. Mutating events are not blindly resent after a disconnect.

The LLM only extracts closed-schema claims and supplies questions. The verifier generates seeded inputs, runs the learner's current code, evaluates whitelisted predicates, and selects a smallest sampled counterexample. Pure rule functions determine scoring, hint costs, trap rewards, and BKT observations. SQLite stores public state snapshots, ordered event records, and mastery values; active session objects remain in memory.

Challenge JSON files are server-only. Explicit public serializers exclude reference solutions, test cases, private diagnoses, locked hints, and unresolved trap truth. Every tutor-authored message, hint, trap assertion, reveal, and debrief passes Leak Guard. Learner text is rendered as text, never interpreted as HTML or executed as a claim.

## Decisions

- **Server-side subprocess runner instead of in-browser Pyodide:** verdicts and score cannot be forged in the browser. A `Runner` protocol leaves room for a stronger hosted executor. The optional client preview was cut.
- **Hint-order conflict:** PRD §7 requires ordered paid unlocks, while the demo demands hint 3 for only two total tokens. Normal sessions strictly enforce the ladder. Demo mode explicitly pre-grants levels 1–2 without charge; it still enforces the level-3 threshold and level-4 denial.
- **Observed-index claims:** `index_within` uses bounded instrumentation of actual subscript reads with `index` and `raises` parameters. This supports the required “reads index 1” claim without relying on keywords for its verdict. A closed `negated` boolean preserves claims such as “never terminates” and “raises an index error.”
- **Small deterministic default domain:** unqualified mock claims sample the singleton `[7]`, producing the specified demo evidence. Explicit edge classes and random/large domains widen coverage; literal lists are safely parsed and bounded. SUPPORTED states the actual sampled count.
- **Windows:** child processes use a Job Object with memory, CPU, and process limits. POSIX uses `rlimit`. Execution fails closed if limits cannot be installed. All imports, filesystem/network entry points, reflective attributes, and indirect calls are denied by the restricted Python subset.
- **Repair feedback:** failures show categories only, including after the second attempt. No hidden test input is echoed. This is stricter than the optional delayed counterexample in PRD §7.6.
- **BKT:** the architecture's update rules take precedence over the illustrative mastery label in the demo. A failed repair adds an incorrect observation, and only a first-attempt pass adds a correct one. A report is never forced to say “Developing.”
- **Persistence:** logs, editor code, custom titles, and mastery are durable in SQLite, enabling `GET /api/sessions/{id}/replay` to restore chat, evidence, score, tokens, hints, and code (reconnecting the WebSocket if the session is still active in memory, or opening read-only otherwise).
- **INCONCLUSIVE & bare family keywords:** `INCONCLUSIVE` only displays `repeated claim` when the distinct-claim hash matches an earlier claim in the same session; otherwise it displays `No testable claim found`. Bare family keywords (`bounds`, `termination`, `edge inputs`, `return properties`) yield `INCONCLUSIVE` with no score change and a concrete Socratic example question for that family.
- **Replay events & E2E ports:** `learner_message` events are persisted to the SQLite event log for replay while the live client avoids duplicating its optimistic message. `vite.config.ts` and `playwright.config.ts` support `BACKEND_PORT` and `PLAYWRIGHT_BASE_URL` overrides (defaulting to `8000` and `http://localhost:5173`).
- **Scope cuts:** Judge0, the optional LLM leak judge, extra challenges 9–10, Pyodide preview, arbitrary pasted-code challenges, deployment, and backup video recording. Eight authored challenges, both provider adapters, SQLite, and the full offline demo are included.

## Known limitations

- **SUPPORTED is not a proof.** Claims cover a bounded named sample, not every possible input. Confidence and natural-language extraction can still be wrong.
- **The sandbox is not a hardened security boundary.** It uses a deliberately restrictive AST subset, restricted builtins, traced steps, process limits, and deadlines. Native operations have a global process deadline; the line tracer enforces a per-case budget for Python loops. Do not expose this local prototype as a public code-execution service; use an isolated production executor for that deployment.
- **Leak Guard reduces but does not eliminate leaks.** Patterns, normalized text, corrected-line checks, and AST similarity cover the tested corpus, not all paraphrases or encodings. The optional LLM judge is not included.
- BKT parameters are illustrative and have not been calibrated with learners. The mock extractor handles the documented vocabulary, not arbitrary English.
- Authentication and multi-user deployment are outside this prototype. Session IDs are capability identifiers. The rate limit is 20 accepted events per minute per session. Sessions are capped at 500 per process.
- Monaco adds a sizeable local bundle. Runtime assets work offline after installation. A provider integration still requires its own network connection.

The original `PRD.md` and `architecture.md` remain unchanged in the project root.
