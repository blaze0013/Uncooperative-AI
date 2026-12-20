import type { Challenge, SessionResponse } from "./types";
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
