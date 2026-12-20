import { create } from "zustand";
import type {
  PublicState,
  Report,
  Repair,
  ServerEvent,
  SessionReplay,
  SessionResponse,
  SessionSummary,
} from "../api/types";

export type ChatItem =
  | { id: string; type: "learner"; text: string }
  | { id: string; type: "event"; event: ServerEvent };

interface SessionStore {
  state: PublicState | null;
  sessions: SessionSummary[];
  code: string;
  entry: string;
  items: ChatItem[];
  report: Report | null;
  repair: Repair | null;
  trap: string | null;
  readOnly: boolean;
  busy: boolean;
  connection: "offline" | "connecting" | "online";
  error: string | null;
  lastServerSeq: number;
  initialize: (response: SessionResponse) => void;
  restore: (replay: SessionReplay) => void;
  setSessions: (sessions: SessionSummary[]) => void;
  setCode: (code: string) => void;
  receive: (event: ServerEvent) => void;
  addLearner: (text: string) => void;
  setBusy: (busy: boolean) => void;
  setConnection: (status: SessionStore["connection"]) => void;
  setError: (error: string | null) => void;
}

export const useSession = create<SessionStore>((set, get) => ({
  state: null,
  sessions: [],
  code: "",
  entry: "total",
  items: [],
  report: null,
  repair: null,
  trap: null,
  readOnly: false,
  busy: false,
  connection: "offline",
  error: null,
  lastServerSeq: 0,
  initialize: (response) =>
    set({
      state: response.state,
      code: response.buggy_code,
      entry: response.entry_fn,
      items: [],
      report: null,
      repair: null,
      trap: null,
      readOnly: false,
      busy: false,
      error: null,
      lastServerSeq: 0,
    }),
  restore: (replay) => {
    const items: ChatItem[] = [];
    let trap: string | null = null;
    let repair: Repair | null = null;
    let maxSeq = 0;
    for (const event of replay.events) {
      if (event.seq > maxSeq) maxSeq = event.seq;
      if (event.type === "learner_message") {
        items.push({
          id: String(event.seq),
          type: "learner",
          text: event.payload.text,
        });
      } else if (event.type === "trap") {
        trap = event.payload.statement;
      } else if (event.type === "trap_result") {
        trap = null;
        items.push({ id: String(event.seq), type: "event", event });
      } else if (event.type === "repair_result") {
        repair = event.payload;
      } else if (
        event.type === "ai_message" ||
        event.type === "evidence" ||
        event.type === "hint"
      ) {
        items.push({ id: String(event.seq), type: "event", event });
      }
    }
    set({
      state: replay.state,
      code: replay.code,
      entry: replay.entry_fn,
      items,
      report: replay.report,
      repair,
      trap,
      readOnly: !replay.can_reconnect,
      busy: false,
      connection: replay.can_reconnect ? "connecting" : "offline",
      error: null,
      lastServerSeq: maxSeq,
    });
  },
  setSessions: (sessions) => set({ sessions }),
  setCode: (code) => set({ code }),
  setBusy: (busy) => set({ busy }),
  setConnection: (connection) => set({ connection }),
  setError: (error) => set({ error }),
  addLearner: (text) =>
    set((s) => ({
      items: [...s.items, { id: crypto.randomUUID(), type: "learner", text }],
    })),
  receive: (event) => {
    if (event.seq <= get().lastServerSeq) return;
    set({ lastServerSeq: event.seq });
    if (event.type === "state") set({ state: event.payload });
    else if (event.type === "trap") set({ trap: event.payload.statement });
    else if (event.type === "trap_result") set({ trap: null });
    else if (event.type === "repair_result") set({ repair: event.payload });
    else if (event.type === "report") set({ report: event.payload });
    else if (event.type === "error") set({ error: event.payload.message });
    if (
      ![
        "state",
        "trap",
        "repair_result",
        "report",
        "error",
        "learner_message",
      ].includes(event.type)
    )
      set((s) => ({
        items: [...s.items, { id: String(event.seq), type: "event", event }],
      }));
  },
}));
