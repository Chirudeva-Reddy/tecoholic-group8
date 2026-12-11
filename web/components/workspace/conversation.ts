import type { Language } from '../../copy';
import type { Evidence, Scenario } from './api';

export type Decision = 'approve' | 'hold' | 'escalate';
export type Reviews = Partial<Record<number, Decision>>;
export type Plan =
  | { phase: 'idle' | 'loading' }
  | { phase: 'error'; unavailable: boolean }
  | { phase: 'ready'; answer: string; language: Language; reviews: Reviews };
export type Turn = { id: number; scenario: Scenario; productName: string } & (
  | { phase: 'loading' | 'error' }
  | { phase: 'ready'; evidence: Evidence; plan: Plan }
);

export function draftLines(answer: string): string[] {
  const supplierAppendix = '\n\nSupplier directory matches (availability unconfirmed):';
  return answer.split(supplierAppendix, 1)[0].split('\n');
}

export function actionText(line: string): string | undefined {
  return line.match(/^\s*(?:[-*+•]|[\d٠-٩۰-۹]+[.)\-])\s+(\S.*)$/u)?.[1];
}
