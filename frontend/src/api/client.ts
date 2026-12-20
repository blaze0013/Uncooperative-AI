import type {
  Challenge,
  Json,
  SessionReplay,
  SessionResponse,
  SessionSummary,
} from "./types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    const body: unknown = await response.json();
    throw new Error(
      typeof body === "object" && body && "detail" in body
        ? String(body.detail)
        : "The server could not complete this request.",
    );
  }
  return response.json() as Promise<T>;
}

export const getChallenges = () => request<Challenge[]>("/api/challenges");

export const createSession = (challenge_id: string, demo_mode: boolean) =>
  request<SessionResponse>("/api/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ challenge_id, demo_mode }),
  });

export const getSessions = () => request<SessionSummary[]>("/api/sessions");

export const getSessionReplay = (id: string) =>
  request<SessionReplay>(`/api/sessions/${id}/replay`);

export const renameSession = (id: string, title: string) =>
  request<{ id: string; title: string }>(`/api/sessions/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });

export const deleteSession = (id: string) =>
  request<{ deleted: boolean; id: string }>(`/api/sessions/${id}`, {
    method: "DELETE",
  });

export const runSingleton = (id: string, code: string) =>
  request<{ input: Json; output: Json; error: string | null }>(
    `/api/sessions/${id}/run_singleton`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code }),
    },
  );
