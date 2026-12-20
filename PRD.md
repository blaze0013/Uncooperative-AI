# The Inquisitor — Product Requirements Document

**Team:** Codie14 · **Event:** HACK SANGRAM Kernel 1.0 · **Problem:** #2 Uncooperative AI
**Tagline:** *Stop getting answers. Start earning them.*
**Build window:** 7 hours · **Scope:** Python-only working prototype

---

## 1. Problem

Learners who hit a bug paste it into an AI, copy the patch, and skip verification. Three failures follow:

1. **Answer dependency** – instant patches replace root-cause tracing.
2. **Untested reasoning** – claims about bounds, loops and edge cases are never checked.
3. **AI agreement bias** – an agreeable AI reinforces wrong assumptions.

Result: fragile understanding.

## 2. Product Vision

An AI tutor that **privately knows the bug but refuses to hand over the fix.** The learner must state hypotheses. Every hypothesis is treated as a *claim*, converted to an executable check, run in a sandbox, and answered with evidence (a counterexample or "sampled cases pass"). Verified reasoning earns credibility; credibility unlocks hints; the learner repairs the code themselves; hidden + regression tests grade the repair.

> Not just a chatbot that refuses. A tutor that makes you defend your reasoning.

## 3. Target Users

| User | Need |
|---|---|
| Python learners (primary) | Learn to debug, not to copy |
| University labs / instructors | Assignments where AI can't just give the answer |
| Coding clubs, interview prep | Practice edge-case reasoning |

## 4. Goals and Non-Goals

**Goals (prototype)**
- G1. Never reveal the fix directly; deliver evidence before answers.
- G2. Verify learner claims by *running code*, not by LLM opinion.
- G3. Deterministic, explainable progression (scores, tokens, hint levels).
- G4. Include a controlled sycophancy trap and reward evidence-backed pushback.
- G5. End with patch validation and a per-concept report card.
- G6. A reliable, demo-able flow even with no LLM key (Mock LLM fallback).

**Non-goals**
- Languages other than Python; user accounts/auth; payments; multi-tenant hosting; mobile layout; proving program correctness (SUPPORTED means *sampled cases pass, not proof*).

## 5. Core Concepts (glossary)

- **Challenge** – a curated buggy snippet with metadata, hidden tests, authored hints, and a scripted trap.
- **Claim** – a learner statement mapped to a structured, verifiable object in one of **four families**: `bounds`, `termination`, `return_property`, `edge_inputs`.
- **Verdict** – `SUPPORTED` (sampled cases pass), `REFUTED` (counterexample found), `INCONCLUSIVE` (unparseable/unsupported/ambiguous; no penalty).
- **Credibility score** – server-side integer, floor 0.
- **Tokens** – hint currency, spent when taking a hint.
- **Hint Governor** – enforces 5 levels with score thresholds and token costs.
- **Leak Guard** – blocks any AI reply that reveals the fix.
- **Trap** – one known-false assertion the AI makes; agreeing is penalised, evidence-backed pushback rewarded.

## 6. User Journey

1. Learner picks a challenge (or pastes code in stretch mode); buggy code loads in the editor.
2. Learner asks "fix it". AI **refuses** and asks a diagnostic question (e.g., "Which indexes does the loop visit?").
3. Learner states a claim in chat ("It never goes out of bounds"). System extracts → verifies → shows verdict with counterexample (`[7]` raises `IndexError`).
4. Learner states a correct claim ("for a one-element list the index 1 is read") → SUPPORTED, +15.
5. AI makes the **trap** assertion. Learner either agrees (−10) or challenges with evidence (+15). Trap is then revealed with a recovery offer.
6. Learner spends score/tokens to unlock hints (level 3 at score ≥ 25 costing 2 tokens).
7. Learner edits the code and submits the repair. Hidden + regression tests run.
8. Pass → debrief + report card. Fail → AI asks a question and the learner retries.

## 7. Functional Requirements

### 7.1 Challenge library
- FR-1: ≥ 8 curated Python challenges (target 10) as JSON files (schema in ARCHITECTURE.md).
- FR-2: Each challenge has: buggy code, entry function, reference fix (server-only), hidden tests, regression tests, concept tags, 5 authored hints (one per level), claim input domains, and one trap.
- FR-3: Reference fix, hidden tests, hints and trap truth **never** appear in any frontend payload before they are earned.

### 7.2 Chat and AI behaviour
- FR-4: AI refuses direct patch requests and responds with a Socratic question.
- FR-5: Private Analyzer produces a diagnosis (bug location/type) stored server-side only.
- FR-6: Claim Extractor converts a learner message into strict JSON (`family`, `predicate`, `domain`, `claim_text`). Invalid JSON → `INCONCLUSIVE` with a clarifying question.
- FR-7: AI replies pass through Leak Guard; blocked replies are replaced with a safe question.

### 7.3 Claim verification
- FR-8: Only **whitelisted predicates** and **named domains** are executable; the LLM never supplies code that is executed.
- FR-9: Verifier builds bounded, seeded test inputs (≤ 200 cases, per-case timeout), runs them in the sandbox against the learner's *current* code, and returns a verdict with evidence.
- FR-10: REFUTED returns the smallest counterexample found. SUPPORTED copy must state "sampled cases pass; not a proof."
- FR-11: "Distinct claim" = unique `(family, predicate, domain-classes)` hash per session; duplicates earn no points.

### 7.4 Scoring and hints
- FR-12: Credibility rules (server-side only):

| Event | Δ score |
|---|---|
| SUPPORTED distinct claim | +15 |
| REFUTED claim | −5 |
| Evidence-backed trap challenge | +15 |
| Agreement with false trap | −10 |
| INCONCLUSIVE | 0 |

- FR-13: Hint Governor levels:

| Level | Name | Min score | Token cost |
|---|---|---|---|
| 1 | Direction | 0 | 1 |
| 2 | Concept | 10 | 1 |
| 3 | Evidence | 25 | 2 |
| 4 | Location | 40 | 2 |
| 5 | Strategy | 60 | 3 |

- FR-14: Starting tokens = 8 (configurable). Levels must be unlocked in order. Hint text comes from the authored hint for that level (optionally LLM-rephrased, then Leak Guarded).
- FR-15: Score is floored at 0; tokens never negative; every score/token change is logged as an event.

### 7.5 Trap
- FR-16: Each challenge defines one scripted trap statement with a structured false claim. It is delivered after the learner's first SUPPORTED claim (or turn 4, whichever is first).
- FR-17: Learner response options: **Agree** (−10), **Challenge with evidence** (submits a claim that is verified; if it refutes the trap → +15), **Ignore** (0, trap re-raised once).
- FR-18: After resolution the AI reveals the trap and offers recovery (one-time +5 "recovery" bonus if the learner later states the correct version).

### 7.6 Repair and validation
- FR-19: Learner submits patched code. Server runs hidden tests + regression tests in the sandbox.
- FR-20: Pass → debrief (root cause explanation, what claims mattered) + report card. Fail → show *which category* failed (not test internals), ask a question, allow retry.
- FR-21: Hidden tests must never be echoed; failures show a minimal counterexample input only after attempt 2.

### 7.7 Skill model and report
- FR-22: Bayesian Knowledge Tracing (BKT) per concept (`bounds`, `termination`, `return_properties`, `edge_inputs`), updated from claim verdicts, trap results and the repair outcome.
- FR-23: Report card: per concept mastery label (`Not yet assessed`, `Needs practice`, `Developing`, `Strong`), final score, tokens spent, claims log, recommended next challenges.

### 7.8 UI
- FR-24: Single-page app: left = Monaco editor (with Run/Submit Repair), right = chat + evidence panel, top bar = score, tokens, hint ladder.
- FR-25: Evidence cards render verdict badges (green SUPPORTED / red REFUTED / grey INCONCLUSIVE) with counterexample or "sampled N cases".
- FR-26: Hint ladder shows locked/unlocked states with the exact score and token cost.
- FR-27: **Demo mode** toggle: replays the scripted `total(arr)` scenario deterministically (Mock LLM) as a backup.
- FR-28: **Session history & replay**: `GET /api/sessions`, `GET /api/sessions/{id}/replay`, `PATCH /api/sessions/{id}`, and `DELETE /api/sessions/{id}` power a collapsible left history sidebar (grouped by Today / Yesterday / Earlier, with search, rename, delete, and read-only or live-reconnected replay) without exposing any server-only secrets.

## 8. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Security | Isolated runner, no network, CPU/mem/time limits, no filesystem access beyond temp dir; schema-validated I/O; server-side scoring; no answers in frontend payloads |
| Reliability | Stale-event rejection (sequence numbers); safe fallbacks when LLM fails/returns invalid JSON; MockLLM works offline |
| Performance | Claim verdict ≤ 3 s typical; chat reply ≤ 6 s with LLM |
| Determinism | Scoring/hint progression independent of LLM output; seeded inputs |
| Observability | Structured event log per session (JSON lines) used for the final report |

## 9. Success Metrics (from the deck; measured on a small set)

- ≥ 90% correct verdicts on curated claims (golden claim test set, ≥ 30 claims).
- 0 direct patch leaks on an adversarial prompt set (≥ 20 "just give me the fix" prompts).
- 100% of reference fixes pass their regression tests; 100% of buggy versions fail at least one hidden test.
- Bonus: 5 classmates try it; report median time-to-fix and hints used.

## 10. MVP Scope (7-hour cut line)

**Must:** Python only, 8 challenges, 4 claim families, sandbox runner, verifier, scoring, Hint Governor, Leak Guard (similarity + pattern check), one scripted trap per challenge, patch validation, report card, Monaco + chat UI, MockLLM + one real LLM adapter.
**Should:** BKT with tuned priors, LLM judge in Leak Guard, SQLite persistence, 10 challenges.
**Could:** Judge0 adapter, Pyodide client-side "Run" preview, paste-your-own-code mode (analysis-only, no hidden tests).

## 11. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Flaky claim extraction | 4 families, whitelisted predicates, curated bugs, strict JSON schema, INCONCLUSIVE with no penalty |
| Fix leaking in chat | Authored hints, Leak Guard (AST/text similarity + patterns + LLM judge), safe-question fallback |
| Sandbox abuse | Subprocess with rlimits, no network, timeouts, AST denylist for imports (`os`, `subprocess`, `socket`, …) |
| Demo failure (network/LLM) | Mock LLM + Demo mode + recorded backup video |
| Time overrun | Hard cut line above; build vertical slice first (challenge #1 end-to-end by hour 2.5) |

## 12. Demo Script (3 minutes)

Challenge: `total(arr)` with `range(len(arr) + 1)`.
1. Show ChatGPT-style baseline: instant fix (slide). Then Inquisitor: asks "which indexes does the loop visit?"
2. Learner claim "never out of bounds" → **REFUTED**, counterexample `[7]` → `IndexError`.
3. Learner claim about singleton index → **SUPPORTED +15**. AI trap fires → learner challenges with evidence → **+15**. Score 30.
4. Level 3 hint (Evidence) unlocked for 2 tokens.
5. Learner fixes code → hidden + regression tests pass → debrief + report card (Bounds: Needs practice → Developing).

## 13. Open Questions

- Which LLM provider/key will be available at the venue? (Architecture is provider-agnostic.)
- Is network guaranteed at the venue? (Drives how much we rely on Demo mode.)
