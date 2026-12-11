import { ArrowRight } from '@phosphor-icons/react';
import { useId, useState, type ReactNode } from 'react';
import type { WorkspaceTranslate } from './copy';
import { actionText, draftLines, type Decision, type Plan } from './conversation';
import { SignOffDialog } from './SignOffDialog';
import { reviewLabel } from './escalation';

const decisions: readonly Decision[] = ['approve', 'hold', 'escalate'];

interface PlanCardProps {
  plan: Plan;
  t: WorkspaceTranslate;
  onDraft: () => void;
  onReview: (line: number, decision: Decision) => void;
  citationTargets: ReadonlyMap<string, string>;
}

export function PlanCard({ plan, t, onDraft, onReview, citationTargets }: PlanCardProps) {
  const [signOffLine, setSignOffLine] = useState<number | null>(null);
  const prefix = useId();
  const lines = plan.phase === 'ready' ? draftLines(plan.answer) : [];
  const signOffAction = signOffLine === null ? undefined : actionText(lines[signOffLine]);
  return <section className="workspace-plan">
    <h3>{t('planTitle')}</h3>
    <p className="workspace-subtle">{t('approval')}</p>
    {plan.phase !== 'ready' && <button type="button" className="button workspace-secondary"
      disabled={plan.phase === 'loading'} onClick={onDraft}>
      {t(plan.phase === 'loading' ? 'planPending' : 'plan')}<ArrowRight className="directional" size={16} aria-hidden="true" />
    </button>}
    {plan.phase === 'ready' && <>
      <p className="workspace-subtle">{t(lines.some(actionText) ? 'sessionReview' : 'noActions')}</p>
      <div className="workspace-draft">
        {lines.map((line, index) => {
          const action = actionText(line);
          if (!action) return line.trim() ? <p key={index} dir="auto" lang={plan.language}>{citedText(line, citationTargets)}</p> : null;
          return <div className="workspace-action" key={index}>
            <p id={prefix + index} dir="auto" lang={plan.language}>{citedText(action, citationTargets)}</p>
            <div role="group" aria-labelledby={prefix + index} className="workspace-decisions">
              {decisions.map((decision) => <button key={decision} type="button" aria-pressed={plan.reviews[index] === decision}
                onClick={() => {
                  if (decision === 'approve') setSignOffLine(index);
                  else onReview(index, decision);
                }}>{t(decision)}</button>)}
            </div>
            <p className="workspace-subtle" role="status">{t(plan.reviews[index] === 'approve' ? 'readyForExecution' : reviewLabel(plan.reviews[index]))}</p>
          </div>;
        })}
      </div>
      {signOffLine !== null && signOffAction && <SignOffDialog action={signOffAction} language={plan.language} t={t}
        onConfirm={() => onReview(signOffLine, 'approve')} onClose={() => setSignOffLine(null)} />}
    </>}
  </section>;
}

function citedText(line: string, targets: ReadonlyMap<string, string>): ReactNode[] {
  return line.split(/(\[[^\]]+\])/u).map((part, index) => {
    const target = targets.get(part.slice(1, -1));
    if (!target || !part.startsWith('[')) return part;
    return <a key={index} href={'#' + target} className="workspace-inline-citation" onClick={(event) => {
      const drawer = document.getElementById(target);
      if (drawer instanceof HTMLDetailsElement) {
        event.preventDefault();
        drawer.open = true;
        drawer.querySelector('summary')?.focus();
        drawer.scrollIntoView({ block: 'nearest' });
      }
    }}><bdi>{part}</bdi></a>;
  });
}
