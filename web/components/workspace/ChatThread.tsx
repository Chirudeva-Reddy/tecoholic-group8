import { ArrowRight } from '@phosphor-icons/react';
import type { RefObject } from 'react';
import type { WorkspaceTranslate } from './copy';
import { EscalationPanel } from './EscalationPanel';
import { EvidenceCard } from './EvidenceCard';
import { PlanCard } from './PlanCard';
import { Pipeline } from './Telemetry';
import type { Decision, Turn } from './conversation';

export const starters = ['jebel', 'jafza', 'hormuz'] as const;
export type Starter = typeof starters[number];

interface ThreadProps {
  t: WorkspaceTranslate;
  intro: string;
  synthetic: string;
  turns: Turn[];
  number: Intl.NumberFormat;
  canLoadExample: boolean;
  list: RefObject<HTMLOListElement | null>;
  onStarter: (starter: Starter) => void;
  onRetry: (turn: Turn) => void;
  onDraft: (turn: Turn) => void;
  onReview: (id: number, line: number, decision: Decision) => void;
}

export function ChatThread({
  t, intro, synthetic, turns, number, canLoadExample, list, onStarter, onRetry, onDraft, onReview,
}: ThreadProps) {
  if (!turns.length) return <div className="workspace-welcome">
    <h2>{t('welcome')}</h2>
    <p>{intro}</p>
    <section className="workspace-starters">
      <h3 className="label">{t('starters')}</h3>
      {starters.map((starter) => <button type="button" key={starter}
        disabled={starter === 'jebel' && !canLoadExample} onClick={() => onStarter(starter)}>
        {t(starter)}<ArrowRight size={18} className="directional" aria-hidden="true" />
      </button>)}
    </section>
  </div>;

  return <ol ref={list} className="workspace-thread" aria-label={t('conversation')}>
    {turns.map((turn) => {
      const citations = new Map<string, string>();
      if (turn.phase === 'ready') {
        for (const { citation } of turn.evidence.passages) {
          if (!citations.has(citation)) citations.set(citation, `evidence-${turn.id}-${citations.size}`);
        }
      }
      return <li key={turn.id} className="workspace-turn">
          <div className="workspace-user-turn">
            <h2 className="label">{t('planner')}</h2>
            <p dir="auto">{turn.scenario.question}</p>
            <ul aria-label={t('context')}>
              <li><bdi>{turn.scenario.product}</bdi></li>
              <li><bdi>{number.format(turn.scenario.delay)}</bdi> {t('dayUnit')}</li>
              <li>{t('safety')} <bdi>{number.format(turn.scenario.safety_stock)}</bdi></li>
            </ul>
          </div>
          <article className="workspace-assistant">
            <div className="workspace-assistant-header">
              <h2 className="label"><span className="brand-mark" aria-hidden="true" />{t('assistant')}</h2>
              <bdi>{turn.productName}</bdi>
            </div>
            <Pipeline t={t} phase={turn.phase} />
            {turn.phase === 'loading' && <p className="workspace-subtle">{t('analyzing')}</p>}
            {turn.phase === 'error' && <div className="workspace-notice">
              <p>{t('error')}</p>
              <button type="button" className="workspace-link" onClick={() => onRetry(turn)}>{t('retryEvidence')}</button>
            </div>}
            {turn.phase === 'ready' && <>
              <EvidenceCard evidence={turn.evidence} scenario={turn.scenario} t={t} number={number} citationTargets={citations} />
              <EscalationPanel turn={turn} t={t} number={number} synthetic={synthetic} />
              <PlanCard plan={turn.plan} t={t} citationTargets={citations} onDraft={() => onDraft(turn)}
                onReview={(line, decision) => onReview(turn.id, line, decision)} />
            </>}
          </article>
      </li>;
    })}
  </ol>;
}
