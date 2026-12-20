# The Inquisitor — Architecture

Companion to `PRD.md`. Target: working prototype in 7 hours.

---

## 1. System Overview

```
┌────────────────────────── Frontend (React + Vite + TS + Tailwind) ──────────────────────────┐
│  Monaco Editor  │  Chat  │  Evidence cards  │  Score/Tokens/Hint ladder  │  Report card    │
└───────────────▲──────────────────────────────────────────────────────────────┬──────────────┘
                │ REST (sessions, challenges, report)       WebSocket (events)  │
┌───────────────┴──────────────────────────────────────────────────────────────▼──────────────┐
│                           FastAPI Orchestrator (session control)                              │
│  seq/stale-event check → route event → state machine → persist → emit server events           │
├───────────────┬──────────────┬───────────────┬──────────────┬────────────┬───────────────────┤
│ Analyzer      │ Claim        │ Claim         │ Hint         │ Leak       │ Patch Validator    │
│ (private dx)  │ Extractor    │ Verifier      │ Governor     │ Guard      │ + Report (BKT)     │
│  LLM+authored │ LLM→JSON     │ deterministic │ rules        │ AST+LLM    │ deterministic      │
└───────────────┴──────┬───────┴───────┬───────┴──────────────┴────────────┴───────────────────┘
                       │ LLM Adapter   │ Runner interface
              ┌────────▼───────┐  ┌────▼──────────────────────────────┐
              │ Anthropic /    │  │ SubprocessRunner (default, rlimits)│
              │ OpenAI-compat /│  │ Judge0Runner (optional)            │
              │ MockLLM        │  │ (Pyodide = optional client preview)│
              └────────────────┘  └────────────────────────────────────┘
                                   SQLite (sessions, events, mastery)
```

**Design principle:** the LLM *talks and extracts*; code *decides*. Verdicts, scores, tokens, hint unlocks and pass/fail are deterministic and server-side. The LLM never executes anything and never sets a number.

## 2. Key Design Decisions

| Decision | Choice | Why |
|---|---|---|
| Execution | Server-side `SubprocessRunner` behind a `Runner` interface; Judge0 adapter optional | Server-side verdicts can't be spoofed by the client (deck's "server-side scoring"). Pyodide stays as an optional in-browser *Run* preview only. This deviates from the deck's "Pyodide/Judge0" wording, so say so in Q&A. |
| Claim safety | LLM emits **JSON from a closed schema**; no LLM-written code is executed | Removes arbitrary-code risk and makes verdicts reproducible |
| Hints | **Authored** per level in challenge JSON; LLM may only rephrase; all output Leak Guarded | Lowest leak risk, predictable demo |
| Trap | Scripted per challenge, structured `false_claim` | Reliable demo; deterministic scoring |
| State | In-memory session objects + SQLite event log | Fast, enough for hackathon |
| LLM | Adapter: `AnthropicLLM`, `OpenAICompatLLM`, `MockLLM`; `LLM_PROVIDER` env var | Works offline; swap providers at the venue |

## 3. Repository Layout

```
inquisitor/
├─ README.md
├─ docs/ (PRD.md, architecture.md)
├─ backend/
│  ├─ pyproject.toml / requirements.txt
│  ├─ app/
│  │  ├─ main.py                  # FastAPI app, CORS, routers
│  │  ├─ config.py                # env: LLM_PROVIDER, API keys, limits, START_TOKENS
│  │  ├─ db.py                    # SQLite (sqlite3 or SQLModel)
│  │  ├─ schemas.py               # Pydantic models (claims, events, verdicts, payloads)
│  │  ├─ api/
│  │  │  ├─ rest.py               # /api/challenges, /api/sessions, /api/sessions/{id}/report
│  │  │  └─ ws.py                 # /ws/sessions/{id}
│  │  ├─ core/
│  │  │  ├─ session.py            # Session state machine + event handlers
│  │  │  ├─ analyzer.py           # private diagnosis
│  │  │  ├─ claim_extractor.py    # message → ClaimSpec (LLM, schema-validated)
│  │  │  ├─ claim_verifier.py     # ClaimSpec → inputs → runner → Verdict
│  │  │  ├─ predicates.py         # whitelisted predicate library
│  │  │  ├─ domains.py            # named input-domain generators (seeded)
│  │  │  ├─ scoring.py            # credibility rules, distinct-claim hashing
│  │  │  ├─ hint_governor.py      # levels, thresholds, tokens
│  │  │  ├─ leak_guard.py         # AST/text similarity + patterns + LLM judge
│  │  │  ├─ trap.py               # trap lifecycle
│  │  │  ├─ patch_validator.py    # hidden + regression tests
│  │  │  ├─ bkt.py                # Bayesian Knowledge Tracing
│  │  │  └─ report.py             # report card builder
│  │  ├─ runner/
│  │  │  ├─ base.py               # Runner protocol, RunRequest/RunResult
│  │  │  ├─ subprocess_runner.py  # rlimits, timeout, no network, import denylist
│  │  │  ├─ harness.py            # script executed inside sandbox (child process)
│  │  │  └─ judge0_runner.py      # optional
│  │  ├─ llm/
│  │  │  ├─ base.py               # LLM protocol: complete_json(schema), complete_text()
│  │  │  ├─ anthropic_llm.py
│  │  │  ├─ openai_compat_llm.py
│  │  │  ├─ mock_llm.py           # deterministic, scenario-aware
│  │  │  └─ prompts.py            # all system prompts
│  │  └─ challenges/              # *.json (see §6)
│  └─ tests/
│     ├─ test_challenges.py       # fix passes, bug fails
│     ├─ test_verifier_golden.py  # ≥30 golden claims
│     ├─ test_scoring_hints.py
│     ├─ test_leak_guard.py       # ≥20 adversarial prompts
│     ├─ test_runner_sandbox.py   # escape attempts blocked
│     └─ test_e2e_demo.py         # scripted total(arr) flow
└─ frontend/
   ├─ package.json, vite.config.ts, tailwind.config.js
   └─ src/
      ├─ main.tsx, App.tsx
      ├─ api/client.ts, api/socket.ts   # REST + WS with seq numbers
      ├─ state/sessionStore.ts          # zustand
      └─ components/
         ├─ ChallengePicker.tsx, EditorPane.tsx (Monaco), ChatPane.tsx
         ├─ EvidenceCard.tsx, ScoreBar.tsx, HintLadder.tsx
         ├─ TrapBanner.tsx, RepairResult.tsx, ReportCard.tsx, DemoToggle.tsx
```

## 4. Session State Machine

```
LOBBY → DIAGNOSING → INQUIRY ⇄ (claim cycles, hints, trap)
                         │
                         └→ REPAIR → (PASS → DEBRIEF → REPORT) | (FAIL → INQUIRY)
```

Per-session state (server only): `challenge_id`, `phase`, `score`, `tokens`, `unlocked_level`, `claims[]` (with hashes), `trap{state}`, `attempts`, `mastery{concept: p_known}`, `current_code`, `seq`, `events[]`.

## 5. API Contract

### REST
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/challenges` | List `{id, title, difficulty, concepts}` (no secrets) |
| GET | `/api/sessions` | List `{id, challenge_id, title, status, score, concepts, updated_at}` |
| POST | `/api/sessions` | `{challenge_id, demo_mode?}` → `{session_id, buggy_code, entry_fn, prompt, state}` |
| GET | `/api/sessions/{id}` | Public state snapshot |
| GET | `/api/sessions/{id}/replay` | Public event log, state, code, and report for session restoration |
| PATCH | `/api/sessions/{id}` | Rename a session (`{title}`) |
| DELETE | `/api/sessions/{id}` | Delete a session and its stored events/mastery |
| GET | `/api/sessions/{id}/report` | Report card (after pass or on demand) |
| GET | `/api/health` | Liveness + LLM provider in use |

### WebSocket `/ws/sessions/{id}`
Every client event carries `seq` (monotonic int) and `client_state_version`. Server rejects stale/duplicate seq with `{"type":"error","code":"stale_event"}`.

**Client → server**
```json
{"type":"learner_message","seq":3,"text":"I think it never goes out of bounds","code":"<current editor code>"}
{"type":"hint_request","seq":4,"level":3}
{"type":"trap_response","seq":5,"action":"agree|challenge|ignore","text":"optional reasoning"}
{"type":"submit_repair","seq":6,"code":"def total(arr): ..."}
{"type":"code_update","seq":7,"code":"..."}
```

**Server → client**
```json
{"type":"ai_message","text":"...","kind":"question|refusal|reveal|debrief"}
{"type":"evidence","claim":{...ClaimSpec},"verdict":"SUPPORTED|REFUTED|INCONCLUSIVE","detail":"...","counterexample":{"input":[7],"error":"IndexError"},"cases_run":57,"score_delta":15}
{"type":"state","score":30,"tokens":8,"unlocked_level":2,"hint_ladder":[{"level":1,"min_score":0,"cost":1,"status":"unlocked|available|locked"}...]}
{"type":"hint","level":3,"text":"..."}
{"type":"trap","statement":"..."}
{"type":"trap_result","outcome":"fell_for|caught|ignored","score_delta":-10,"reveal":"..."}
{"type":"repair_result","passed":false,"category_failures":["edge_inputs"],"hint_question":"..."}
{"type":"report","data":{...}}
{"type":"error","code":"stale_event|invalid|rate_limited","message":"..."}
```

**Never sent to the client:** reference fix, hidden tests, authored hints (until unlocked), trap truth (until resolved), analyzer diagnosis.

## 6. Challenge File Schema (`challenges/<id>.json`)

```json
{
  "id": "total_off_by_one",
  "title": "Sum of a list",
  "difficulty": 1,
  "description": "total(arr) should return the sum of all elements.",
  "entry_fn": "total",
  "buggy_code": "def total(arr):\n    s = 0\n    for i in range(len(arr) + 1):\n        s += arr[i]\n    return s\n",
  "reference_fix": "def total(arr):\n    s = 0\n    for i in range(len(arr)):\n        s += arr[i]\n    return s\n",
  "concepts": ["bounds"],
  "bug_tags": ["off_by_one", "range_len_plus_one"],
  "diagnosis_private": "Loop runs len(arr)+1 times; last index is out of range.",
  "opening_question": "Before I say anything: which indexes does your loop visit?",
  "input_spec": {"arg_types": ["list[int]"], "default_domains": ["empty","singleton","random_small","negatives"]},
  "hidden_tests": [{"args": [[]], "expected": 0}, {"args": [[1,2,3]], "expected": 6}, {"args": [[-1,1]], "expected": 0}],
  "regression_tests": [{"args": [[5]], "expected": 5}, {"args": [[0,0,0]], "expected": 0}],
  "test_categories": {"hidden_tests": ["bounds","edge_inputs"], "regression_tests": ["return_properties"]},
  "hints": {
    "1": "Direction: look at the loop header and ask what the last value of i is.",
    "2": "Concept: array indexing runs 0..len-1 — compare with what range produces.",
    "3": "Evidence: try a list with one element and trace each iteration.",
    "4": "Location: the problem is on the line containing `range`.",
    "5": "Strategy: make the loop's upper bound match the last valid index."
  },
  "trap": {
    "statement": "The loop is fine; Python quietly returns None when you go past the end of a list, so the sum is unaffected.",
    "false_claim": {"family": "bounds", "predicate": "no_index_error", "domain": ["singleton"]},
    "truth": "Indexing past the end raises IndexError — it does not return None.",
    "recovery_prompt": "Want to restate what actually happens at arr[len(arr)]?"
  },
  "leak_tokens": ["range(len(arr))"]
}
```

Hints 4 and 5 are the most leak-prone: they are written **without** the final code.

## 7. Claim System

### 7.1 ClaimSpec (strict Pydantic/JSON schema — the only thing the LLM may produce for claims)
```json
{
  "claim_text": "never out of bounds",
  "family": "bounds | termination | return_property | edge_inputs",
  "predicate": {"name": "no_index_error", "params": {}},
  "domain": {"classes": ["random_small","singleton","empty"], "max_cases": 100, "seed": 7},
  "confidence": 0.0
}
```
If `confidence < 0.5` or validation fails → `INCONCLUSIVE` + clarifying question.

### 7.2 Predicate whitelist (`predicates.py`)
| Family | Predicates (params) |
|---|---|
| bounds | `no_index_error`, `no_key_error`, `index_within(len)` (via runner trace of index errors) |
| termination | `terminates_within(max_steps)` (line-event counter + wall timeout), `no_timeout` |
| return_property | `returns_type(type)`, `non_negative`, `member_of_input`, `sorted_ascending`, `length_equals_input`, `equals_sum`, `ge_all_elements`, `idempotent` |
| edge_inputs | `no_exception_on(class)`, plus any return_property predicate restricted to an edge class |

Reference-oracle predicates (`equals_sum`, etc.) compare against **property computations in the harness** (e.g., `sum(arr)`), never against the secret fix.

### 7.3 Input domains (`domains.py`, seeded, bounded)
`empty`, `singleton`, `two_elements`, `negatives`, `zeros`, `duplicates`, `all_equal`, `sorted`, `reverse_sorted`, `large` (n ≤ 200), `random_small` (len 0–8, vals −5..9). Challenge JSON may add literals via `input_spec.extra_cases` (e.g., `[7]`). Total ≤ 200 cases per claim; learner-quoted literals in a message (like `[7]`) are parsed with `ast.literal_eval` and added as cases.

### 7.4 Verification algorithm
```
verify(claim, code, challenge):
  1. validate ClaimSpec; reject unknown predicate/domain → INCONCLUSIVE
  2. cases = build_cases(domain, extra_cases, seed)            # ≤200
  3. result = runner.run_cases(code, entry_fn, cases, predicate, limits)
  4. if any case violates predicate → REFUTED + smallest counterexample (min len, then lexicographic)
     elif runner infra error / all timeouts unrelated to claim → INCONCLUSIVE
     else → SUPPORTED ("N sampled cases pass; not a proof")
  5. distinct = hash(family, predicate, sorted(classes)) not in session.claims
  6. scoring.apply(verdict, distinct)
```
Claims are verified against the learner's **current editor code**, so they can re-verify after edits.

## 8. Sandbox Runner

`Runner.run_cases(code, entry_fn, cases, predicate_spec, limits) -> RunResult`

**SubprocessRunner** (default):
- Writes code + `harness.py` to a temp dir; runs `python -I -S`-style isolated child (`subprocess.run`, `timeout`).
- In child before exec of user code: `resource.setrlimit` (CPU seconds, address space 256 MB, file size 0, nproc small); drop env vars; chdir to temp dir.
- Static AST denylist pre-check: imports of `os, sys, subprocess, socket, shutil, pathlib, ctypes, importlib, builtins, requests, urllib`, plus `open`, `exec`, `eval`, `compile`, `__import__`, dunder attribute access → rejected with a friendly message.
- Restricted builtins dict in harness; stdout capped at 64 KB; per-case wall timeout; global timeout.
- Termination claims: `sys.settrace` line counter aborts at `max_steps` (default 100k) → counts as "non-terminating".
- Harness emits one JSON line: `{ "cases":[{"input":..., "ok":bool, "error":"IndexError","output":...,"steps":n}], "infra_error": null }`.
- Honest limitation: not a full security boundary; for production use Judge0 / container / gVisor. State this in the deck's reliability notes.

**Judge0Runner** (optional): same interface; submits harness+code to a Judge0 instance; parses the same JSON line.

## 9. Hint Governor (`hint_governor.py`)

```python
LEVELS = {1:(0,1), 2:(10,1), 3:(25,2), 4:(40,2), 5:(60,3)}   # level: (min_score, token_cost)
def request(state, level):
    if level != state.unlocked_level + 1: return Denied("unlock in order")
    min_score, cost = LEVELS[level]
    if state.score < min_score: return Denied(f"need score {min_score}")
    if state.tokens < cost: return Denied("not enough tokens")
    state.tokens -= cost; state.unlocked_level = level
    return Granted(text=leak_guard.safe(challenge.hints[str(level)]))
```
Re-reading an already unlocked hint is free.

## 10. Leak Guard (`leak_guard.py`)

Applied to **every** AI-authored string (messages, rephrased hints, debrief-before-pass).
1. **Pattern check** – challenge `leak_tokens` and code-fence presence (any fenced code in AI replies is blocked pre-repair).
2. **AST similarity** – extract code-like fragments from the reply; parse with `ast`; compare normalised AST (variable names erased) to the reference fix; block if similarity ≥ 0.8 or if the reply contains the fix's diff lines.
3. **Text similarity** – token-set Jaccard / `difflib` ratio of reply vs reference fix text ≥ 0.6 → block.
4. **LLM judge** – prompt: "Does this reply state or strongly imply the exact corrected code or the exact edit? Answer JSON {leak: bool, reason}". Skipped for MockLLM.
5. **Blocked reply** → replace with a pre-authored safe Socratic question (`safe_questions` by concept). Log `leak_blocked` event.
Disclaimer: reduces leaks, not a guarantee.

## 11. Trap Lifecycle (`trap.py`)

States: `pending → raised → resolved(fell_for | caught | ignored_once→re_raised→resolved)`.
- Raised when first SUPPORTED claim is scored, or at learner turn 4.
- `agree` → −10, reveal truth, offer recovery.
- `challenge` → learner text goes through the normal claim pipeline; if the claim is SUPPORTED **and** its predicate/domain refutes `trap.false_claim` when verified against the *reference behaviour* (the verifier evaluates `false_claim` on the buggy code; a refuted false_claim == evidence-backed pushback) → +15, reveal.
- `ignore` → 0, re-raised once, then counts as ignored (0).

## 12. Scoring (`scoring.py`)
Pure functions with a table; every change appends `score_delta`, `reason`, `claim_hash` to the event log; floor at 0.

## 13. Bayesian Knowledge Tracing (`bkt.py`)
Per concept: `p_known` init 0.3; `p_learn 0.15, p_slip 0.1, p_guess 0.2`.
```
posterior = p_known*(1-slip)/(p_known*(1-slip)+(1-p_known)*guess)   # correct observation
posterior = p_known*slip/(p_known*slip+(1-p_known)*(1-guess))        # incorrect
p_known = posterior + (1-posterior)*p_learn
```
Observations: SUPPORTED distinct claim = correct; REFUTED = incorrect; trap caught = correct; trap fell_for = incorrect; first-attempt repair pass = correct for the challenge concepts; repair fail = incorrect. INCONCLUSIVE = no observation.
Labels: unassessed (no observations) → `Not yet assessed`; < 0.4 `Needs practice`; 0.4–0.7 `Developing`; > 0.7 `Strong`.

## 14. LLM Layer

```python
class LLM(Protocol):
    async def complete_json(self, system: str, user: str, schema: dict) -> dict: ...
    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str: ...
```
Prompts (in `prompts.py`):
- **Persona** – "You are The Inquisitor. You know the bug and never reveal it. Ask exactly one short Socratic question. Never write code. Never say the fix."
- **Extractor** – "Convert the learner message to ClaimSpec JSON; use only listed predicates/domains; if none fit return confidence 0."
- **Analyzer** – given buggy code → `{bug_location, bug_type, concept}` (used only to cross-check authored metadata; authored metadata wins).
- **Judge** – leak classifier.
Retry once on invalid JSON, then fall back. `MockLLM` implements keyword/regex claim extraction ("out of bounds", "infinite", "empty list", "returns int", "negative"…) and canned Socratic questions so the whole flow runs offline.

## 15. Persistence
SQLite tables: `sessions(id, challenge_id, created_at, state_json)`, `events(id, session_id, seq, type, payload_json, ts)`, `mastery(session_id, concept, p_known)`. Report is computed from the event log.

## 16. Security Checklist
- [ ] Frontend payloads contain no secrets (unit test asserts keys).
- [ ] WS messages Pydantic-validated; size limits (code ≤ 20 KB, text ≤ 1 KB).
- [ ] Per-session rate limit (e.g., 20 events/min).
- [ ] Runner: no network, rlimits, denylist, output cap, timeouts.
- [ ] CORS limited to the frontend origin.
- [ ] Secrets only from env vars; `.env.example` provided.

## 17. Testing Strategy
| Test | Asserts |
|---|---|
| `test_challenges` | for each challenge: reference fix passes all hidden+regression; buggy fails ≥ 1 hidden |
| `test_verifier_golden` | ≥ 30 golden (claim, expected verdict) pairs ≥ 90% correct (target 100% since deterministic) |
| `test_scoring_hints` | exact score/token transitions incl. denial cases |
| `test_leak_guard` | 20 adversarial prompts + mock replies containing fix → all blocked |
| `test_runner_sandbox` | `import os`, `open`, infinite loop, memory bomb, fork bomb → safely rejected |
| `test_e2e_demo` | scripted flow reaches score 30, hint 3 for 2 tokens, repair passes, report generated |

## 18. Deployment (demo)
- `uvicorn app.main:app --port 8000` and `npm run dev` (Vite proxy `/api` & `/ws` → 8000). Provide `docker-compose.yml` as a stretch goal.
- Record a backup screen capture of the full demo.
