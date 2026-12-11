import * as m from 'motion/react-m';
import { useReducedMotion } from 'motion/react';
import { CaretDown, FileText } from '@phosphor-icons/react';
import type { WorkspaceTranslate } from './copy';
import type { Evidence, Scenario } from './api';
import { dismissDisclosure } from './ContextRail';
import { DepletionGauge } from './Telemetry';

interface EvidenceCardProps {
  evidence: Evidence;
  scenario: Scenario;
  t: WorkspaceTranslate;
  number: Intl.NumberFormat;
  citationTargets: ReadonlyMap<string, string>;
}

export function EvidenceCard({ evidence, scenario, t, number, citationTargets }: EvidenceCardProps) {
  const reduced = useReducedMotion();
  const { days_until_stockout, stock_at_arrival, shortage_units } = evidence.inventory;
  return <m.div className="workspace-evidence" initial={reduced ? false : { opacity: 0, y: 8 }}
    animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.24 }}>
    <section>
      <h3>{t('results')}</h3>
      <p className="workspace-subtle">{t('snapshot')} <bdi>{evidence.as_of}</bdi></p>
      <dl className="metrics">
        <div><dt>{t('daysOfCover')}</dt><dd>{number.format(days_until_stockout)}</dd></div>
        <div><dt>{t('stockAtArrival')}</dt><dd>{number.format(stock_at_arrival)}</dd></div>
        <div><dt>{t('unitsShort')}</dt><dd>{number.format(shortage_units)}</dd></div>
      </dl>
      <DepletionGauge t={t} number={number} stockout={days_until_stockout} arrival={scenario.delay} />
    </section>
    {evidence.passages.length > 0 && <section>
      <h3>{t('passages')}</h3>
      <div className="workspace-sources">
        {Array.from(citationTargets, ([citation, id]) => <details key={citation} id={id} onKeyDown={dismissDisclosure}>
          <summary><FileText size={16} aria-hidden="true" /><bdi>[{citation}]</bdi><CaretDown size={14} aria-hidden="true" /></summary>
          {evidence.passages.filter((passage) => passage.citation === citation).map((passage, index) =>
            <blockquote key={index} dir="auto">{passage.text}</blockquote>)}
        </details>)}
      </div>
    </section>}
    <details className="workspace-disclosure" onKeyDown={dismissDisclosure}>
      <summary>{t('suppliers')} <bdi>({number.format(evidence.suppliers.length)})</bdi><CaretDown size={16} aria-hidden="true" /></summary>
      {evidence.suppliers.length ? <>
        <ul>{evidence.suppliers.map((supplier, index) => <li key={index} dir="auto">{supplier}</li>)}</ul>
        <p>{t('availability')}</p>
      </> : <p>{t('noSuppliers')}</p>}
    </details>
  </m.div>;
}
