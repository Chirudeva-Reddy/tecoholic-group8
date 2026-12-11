import { ComparisonStrip } from './ComparisonStrip';
import { AnimatePresence, useReducedMotion } from 'motion/react';
import { useCallback, useState } from 'react';
import { HeroSection } from './HeroSection';
import { LaunchScreen, launchSessionKey } from './LaunchScreen';
import type { Language, Translate } from '../copy';
import { ShowcaseSection } from './ShowcaseSection';
import { CorridorTopology } from './CorridorTopology';
import { CapabilityGrid } from './CapabilityGrid';


const modules = [
  { title: 'visibility', body: 'visibilityBody', cta: 'compare', href: '/workspace' },
  { title: 'evidence', body: 'evidenceBody', cta: 'inspect', href: '/workspace' },
  { title: 'review', body: 'reviewBody', cta: 'approvals', href: '#planner-review' },
] as const;

export function Landing({ t, language }: { t: Translate; language: Language }) {
  const reduced = useReducedMotion();
  const [launch, setLaunch] = useState<boolean>(() => !window.location.hash && sessionStorage.getItem(launchSessionKey) !== '1');
  const dismissLaunch = useCallback(() => setLaunch(false), []);
  const showLaunch: boolean = launch && !reduced;
  return <main id="main" tabIndex={-1}>
    <AnimatePresence>{showLaunch && <LaunchScreen t={t} onFinish={dismissLaunch} />}</AnimatePresence>
    <HeroSection t={t} language={language} />
    <section id="telemetry" className="narrative frame" aria-labelledby="narrative-title">
      <h2 className="thesis" id="narrative-title">{t('quoteStart')}{t('quoteArabicLead')}<em>{t('quoteAccent')}</em>{t('quoteEnd')}</h2>
      <div className="principles">
        {modules.map(({ title, body }) => <article key={title} id={title === 'review' ? 'planner-review' : undefined}><h3>{t(title)}</h3><p>{t(body)}</p></article>)}
      </div>
    </section>
    <CorridorTopology t={t} />
    <ShowcaseSection t={t} language={language} />
    <ComparisonStrip t={t} />
    <CapabilityGrid t={t} modules={modules} />
  </main>;
}
