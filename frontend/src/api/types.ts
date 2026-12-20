export type Verdict = "SUPPORTED" | "REFUTED" | "INCONCLUSIVE";
export type Phase =
  | "LOBBY"
  | "DIAGNOSING"
  | "INQUIRY"
  | "REPAIR"
  | "DEBRIEF"
  | "REPORT";
export type Family =
  | "bounds"
  | "termination"
  | "return_property"
  | "edge_inputs";
export type DomainName =
  | "empty"
  | "singleton"
  | "two_elements"
  | "negatives"
  | "zeros"
  | "duplicates"
  | "all_equal"
  | "sorted"
  | "reverse_sorted"
  | "large"
  | "random_small";
export type PredicateName =
  | "no_index_error"
  | "no_key_error"
  | "index_within"
  | "terminates_within"
  | "no_timeout"
  | "returns_type"
  | "non_negative"
  | "member_of_input"
  | "sorted_ascending"
  | "length_equals_input"
  | "equals_sum"
  | "ge_all_elements"
  | "idempotent"
  | "no_exception_on";
export type Json =
  | null
  | boolean
  | number
  | string
  | Json[]
  | { [key: string]: Json };
export interface Claim {
  claim_text: string;
  family: Family;
  predicate: {
    name: PredicateName;
    params: Record<string, string | number | boolean>;
    negated: boolean;
  };
  domain: { classes: DomainName[]; max_cases: number; seed: number };
  confidence: number;
}
export interface Evidence {
  claim: Claim | null;
  verdict: Verdict;
  detail: string;
  interpreted_as?: string;
  counterexample: {
    input: Json;
    error: string | null;
    output: Json;
    observed_indices: number[];
  } | null;
  cases_run: number;
  score_delta: number;
  distinct?: boolean;
  repeated?: boolean;
  context?: string;
}
export interface Challenge {
  id: string;
  title: string;
  difficulty: number;
  description: string;
  concepts: string[];
}
export interface Hint {
  level: number;
  name: string;
  min_score: number;
  cost: number;
  status: "locked" | "available" | "unlocked";
}
export interface PublicState {
  session_id: string;
  challenge_id: string;
  phase: Phase;
  score: number;
  tokens: number;
  unlocked_level: number;
  state_version: number;
  last_client_seq: number;
  hint_ladder: Hint[];
  demo_mode: boolean;
  attempts: number;
  trap_state: string;
  provider?: string;
  hints: Record<string, string>;
}
export interface Report {
  score: number;
  tokens_spent: number;
  attempts: number;
  evidence_backed?: boolean;
  mastery: Record<
    string,
    { p_known: number; observations: number; label: string }
  >;
  claims: Evidence[];
  keep_questioning?: string[];
  recommended_next: { id: string; title: string }[];
}
export interface Repair {
  passed: boolean;
  category_failures: string[];
  hint_question: string;
  evidence_backed?: boolean;
  syntax_error?: boolean;
  syntax_error_line?: number | null;
}
type Envelope<T extends string, P> = {
  type: T;
  payload: P;
  seq: number;
  state_version: number;
};
export type ServerEvent =
  | Envelope<
      "ai_message",
      { text: string; kind: "question" | "refusal" | "reveal" | "debrief" }
    >
  | Envelope<"learner_message", { text: string }>
  | Envelope<"evidence", Evidence>
  | Envelope<"state", PublicState>
  | Envelope<"hint", { level: number; text: string; cost: number }>
  | Envelope<"trap", { statement: string }>
  | Envelope<
      "trap_result",
      {
        outcome: "caught" | "fell_for" | "ignored" | "recovered";
        score_delta: number;
        reveal: string;
      }
    >
  | Envelope<"repair_result", Repair>
  | Envelope<"report", Report>
  | Envelope<"error", { code: string; message: string }>;
export type ClientAction =
  | { type: "learner_message"; text: string; code: string }
  | { type: "hint_request"; level: number }
  | {
      type: "trap_response";
      action: "agree" | "challenge" | "ignore";
      text: string;
      code?: string;
    }
  | { type: "submit_repair" | "code_update"; code: string };
export type ClientEvent = ClientAction & {
  seq: number;
  client_state_version: number;
};
export interface SessionResponse {
  session_id: string;
  buggy_code: string;
  entry_fn: string;
  prompt: string;
  state: PublicState;
}
export interface SessionSummary {
  id: string;
  challenge_id: string;
  title: string;
  status: "solved" | "in_progress" | "abandoned";
  score: number;
  concepts: string[];
  updated_at: string;
}
export interface SessionReplay {
  session_id: string;
  challenge_id: string;
  title: string;
  status: "solved" | "in_progress" | "abandoned";
  entry_fn: string;
  code: string;
  state: PublicState;
  events: ServerEvent[];
  report: Report | null;
  can_reconnect: boolean;
}
