import { create } from "zustand";
import type {
  PublicState,
  Report,
  Repair,
  ServerEvent,
  SessionResponse,
} from "../api/types";
export type ChatItem =
  | { id: string; type: "learner"; text: string }
  | { id: string; type: "event"; event: ServerEvent };
interface SessionStore {
  state: PublicState | null;
  code: string;
  entry: string;
  items: ChatItem[];
  report: Report | null;
  repair: Repair | null;
  trap: string | null;
  busy: boolean;
  connection: "offline" | "connecting" | "online";
  error: string | null;
  lastServerSeq: number;
  initialize: (response: SessionResponse) => void;
  setCode: (code: string) => void;
  receive: (event: ServerEvent) => void;
  addLearner: (text: string) => void;
  setBusy: (busy: boolean) => void;
  setConnection: (status: SessionStore["connection"]) => void;
  setError: (error: string | null) => void;
}
export const useSession = create<SessionStore>((set, get) => ({
  state: null,
  code: "",
  entry: "total",
  items: [],
  report: null,
  repair: null,
  trap: null,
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
      busy: false,
      error: null,
      lastServerSeq: 0,
    }),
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
      !["state", "trap", "repair_result", "report", "error"].includes(
        event.type,
      )
    )
      set((s) => ({
        items: [...s.items, { id: String(event.seq), type: "event", event }],
      }));
  },
}));
