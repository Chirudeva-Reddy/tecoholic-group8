import { m, useReducedMotion } from 'motion/react';
import { ArrowUpRight } from '@phosphor-icons/react';
import type { CopyKey, Translate } from '../copy';

const paths = {
  visibility: 'M3 4v17h18M7 8l5 5 4-2 4 6',
  evidence: 'M6 2h8l5 5v15H6ZM14 2v6h5M9 12h7m-7 4h5',
  review: 'M12 2l8 4v6c0 4-3 7-8 10-5-3-8-6-8-10V6ZM8 12l3 3 5-6',
} as const;

interface Capability {
  title: keyof typeof paths;
  cta: CopyKey;
  href: string;
}

export function CapabilityGrid({ t, modules }: { t: Translate; modules: readonly Capability[] }) {
  const reduced = useReducedMotion();
  const arrow = <ArrowUpRight className="directional" aria-hidden="true" size={18} />;
  return <section id="intelligence" className="capabilities frame" aria-labelledby="modules-title">
    <h2 id="modules-title">{t('modules')}</h2>
    <div className="modules">
      {modules.map(({ title, cta, href }) => <m.a className="module" key={title} href={href}
        initial="rest" animate="rest" whileHover="engaged" whileFocus="engaged"
        whileTap={reduced ? undefined : { scale: .99 }} transition={{ type: 'spring', stiffness: 350, damping: 22 }}>
        <span className="module-icon">
          <svg width="29" height="29" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.35" strokeLinejoin="round" aria-hidden="true">
            <path d={paths[title]} opacity=".6" />
            <m.path d={paths[title]} variants={{ rest: { pathLength: 0, opacity: 0 },
              engaged: { pathLength: reduced ? 0 : 1, opacity: reduced ? 0 : 1 } }} transition={{ duration: reduced ? 0 : .45 }} />
          </svg>
        </span>
        <h3>{t(title)}</h3>
        <span className="module-link">{t(cta)}{arrow}</span>
      </m.a>)}
    </div>
  </section>;
}
