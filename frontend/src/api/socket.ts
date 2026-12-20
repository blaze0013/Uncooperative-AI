import type { ClientAction, ClientEvent, ServerEvent } from "./types";
import { useSession } from "../state/sessionStore";

export class SessionSocket {
  private socket: WebSocket | null = null;
  private stopped = false;
  private retries = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private nextSeq = 0;
  private pending: number | null = null;

  constructor(private sessionId: string) {
    this.nextSeq = useSession.getState().state?.last_client_seq ?? 0;
    this.connect();
  }

  private detach(ws: WebSocket | null) {
    if (!ws) return;
    ws.onopen = null;
    ws.onmessage = null;
    ws.onclose = null;
  }

  private connect() {
    if (this.stopped) return;
    if (this.timer) {
      clearTimeout(this.timer);
      this.timer = null;
    }
    if (this.socket) {
      this.detach(this.socket);
      if (this.socket.readyState <= WebSocket.OPEN) {
        this.socket.close();
      }
      this.socket = null;
    }
    const store = useSession.getState();
    store.setConnection("connecting");
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(
      `${protocol}//${location.host}/ws/sessions/${this.sessionId}?after=${store.lastServerSeq}`,
    );
    this.socket = ws;

    ws.onopen = () => {
      if (this.stopped || this.socket !== ws) return;
      this.retries = 0;
      const state = useSession.getState();
      state.setConnection("online");
      state.setError(null);
    };

    ws.onmessage = (message) => {
      if (this.stopped || this.socket !== ws) return;
      let event: ServerEvent;
      try {
        event = JSON.parse(String(message.data)) as ServerEvent;
      } catch {
        useSession.getState().setError("Received an unreadable server event.");
        return;
      }
      if (!Number.isSafeInteger(event.seq) || !event.type || !event.payload)
        return;
      useSession.getState().receive(event);
      if (event.type === "state") {
        this.nextSeq = Math.max(this.nextSeq, event.payload.last_client_seq);
        if (
          this.pending !== null &&
          (event.payload.last_client_seq >= this.pending ||
            event.payload.phase === "INQUIRY")
        ) {
          this.pending = null;
          useSession.getState().setBusy(false);
        }
      }
    };

    ws.onclose = (event) => {
      if (this.stopped || this.socket !== ws) return;
      this.socket = null;
      const state = useSession.getState();
      state.setConnection("offline");
      state.setBusy(false);
      this.pending = null;
      if (event.code === 1008) {
        state.setError(
          "This session is unavailable. Start a new investigation.",
        );
        return;
      }
      state.setError(
        "Connection interrupted. Reconnecting; unsent actions can be retried.",
      );
      this.timer = setTimeout(
        () => this.connect(),
        Math.min(1000 * 2 ** this.retries++, 10000),
      );
    };
  }

  send(action: ClientAction): boolean {
    const store = useSession.getState();
    if (
      this.socket?.readyState !== WebSocket.OPEN ||
      !store.state ||
      this.pending !== null
    )
      return false;
    const event: ClientEvent = {
      ...action,
      seq: ++this.nextSeq,
      client_state_version: store.state.state_version,
    };
    this.pending = event.seq;
    store.setBusy(true);
    store.setError(null);
    this.socket.send(JSON.stringify(event));
    return true;
  }

  close() {
    this.stopped = true;
    if (this.timer) {
      clearTimeout(this.timer);
      this.timer = null;
    }
    this.detach(this.socket);
    if (this.socket && this.socket.readyState <= WebSocket.OPEN) {
      this.socket.close();
    }
    this.socket = null;
  }
}
