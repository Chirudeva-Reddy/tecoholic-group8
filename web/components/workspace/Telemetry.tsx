import { useReducedMotion } from 'motion/react';
import * as m from 'motion/react-m';
import type { WorkspaceTranslate } from './copy';

interface PipelineProps {
  t: WorkspaceTranslate;
  phase: 'loading' | 'ready' | 'error';
}

export function Pipeline({ t, phase }: PipelineProps) {
  const steps = ['inventoryTool', 'retrieval', 'guardrail'] as const;
  return <figure className={'workspace-pipeline workspace-pipeline--' + phase} aria-label={t('pipeline')}>
    <ol>
      {steps.map((step, index) => <li key={step}>
        <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" />
          {phase === 'ready'
            ? <path d="m7.5 12 3 3 6-6" fill="none" stroke="currentColor" strokeWidth="1.8" />
            : <text x="12" y="12" textAnchor="middle" dominantBaseline="central">{index + 1}</text>}
        </svg>
        <span>{t(step)}</span>
      </li>)}
    </ol>
    <svg className="workspace-pipeline-line directional" viewBox="0 0 300 6" preserveAspectRatio="none" aria-hidden="true">
      <path d="M0 3H300" className="workspace-pipeline-track" />
      {phase !== 'error' && <path d="M0 3H300" pathLength="100" className="workspace-pipeline-signal" />}
    </svg>
  </figure>;
}

interface GaugeProps {
  t: WorkspaceTranslate;
  stockout: number;
  arrival: number;
  number: Intl.NumberFormat;
}

export function DepletionGauge({ t, stockout, arrival, number }: GaugeProps) {
  const reduced = useReducedMotion();
  const horizon = Math.max(stockout, arrival) || 1;
  const stockoutX = 8 + 304 * stockout / horizon;
  const arrivalX = 8 + 304 * arrival / horizon;
  return <figure className="workspace-gauge">
    <svg className="directional" viewBox="0 0 320 36" preserveAspectRatio="none" aria-hidden="true">
      <path d="M8 18H312" className="workspace-gauge-track" />
      <m.path d={`M8 18H${stockoutX}`} className="workspace-gauge-cover" fill="none"
        initial={reduced ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.45 }} />
      <circle cx={stockoutX} cy="18" r="4" className="workspace-gauge-stockout" />
      <path d={`M${arrivalX} 5V31`} className="workspace-gauge-arrival" />
    </svg>
    <figcaption>
      <span><i className="workspace-key-stockout" />{t('stockoutDay')} <bdi>{number.format(stockout)}</bdi></span>
      <span><i className="workspace-key-arrival" />{t('arrivalDay')} <bdi>{number.format(arrival)}</bdi></span>
    </figcaption>
  </figure>;
}
