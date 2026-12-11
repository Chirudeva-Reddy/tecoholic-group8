import type { DecisionRecord, Facts } from "./api";

export type DraftState = "idle" | "loading" | "error" | "unavailable";
export type Turn = { id: number; facts: Facts; productName: string } & (
  | { phase: "loading" | "error" }
  | { phase: "ready"; record: DecisionRecord; draft: DraftState }
);
export type ReadyTurn = Extract<Turn, { phase: "ready" }>;

const storageKey = "masar-decisions";

/** Decisions live on the server. This browser only remembers the last few it opened. */
export function rememberedDecisions(): string[] {
  const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? "[]");
  return Array.isArray(saved)
    ? saved.filter((id): id is string => typeof id === "string")
    : [];
}

export function rememberDecisions(ids: string[]): void {
  localStorage.setItem(storageKey, JSON.stringify(ids.slice(-5)));
}
