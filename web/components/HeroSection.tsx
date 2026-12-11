import { ArrowDownRight } from '@phosphor-icons/react';
import { m, useReducedMotion, useScroll, useTransform, type MotionValue } from 'motion/react';
import { useRef } from 'react';
import type { Language, Translate } from '../copy';

const ease = [.22, 1, .36, 1] as const;
const layers: readonly number[] = [4, 3, 2, 1];

function EchoLayer({ layer, text, progress, direction }: {
  layer: number;
  text: string;
  progress: MotionValue<number>;
  direction: number;
}) {
  const x = useTransform(progress, [0, 1], ['0em', `${direction * layer * .026}em`]);
  const y = useTransform(progress, [0, 1], ['0em', `${layer * .026}em`]);
  return <m.span className="echo-depth" aria-hidden="true" style={{ x, y }}>
    <m.span className={'echo-layer layer-' + layer}
      initial={{ x: `${-direction * layer * .033}em`, y: `${-layer * .033}em` }}
      animate={{ x: `${-direction * layer * .052}em`, y: `${-layer * .052}em` }}
      transition={{ duration: .36, ease, delay: layer * .035 }}>{text}</m.span>
  </m.span>;
}

export function HeroSection({ t, language }: { t: Translate; language: Language }) {
  const hero = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: hero, offset: ['start start', 'end start'] });
  const reduced = useReducedMotion();
  const direction: number = language === 'ar' ? -1 : 1;
  return <section className="hero" id="top" ref={hero}>
    <svg className="hero-contours" viewBox="0 0 1400 740" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <m.path d="M-80 586C201 628 320 526 445 437S640 368 764 398 1006 398 1106 292 1315 218 1490 263 M-80 617C201 659 336 553 467 464S660 397 786 427 1018 428 1127 320 1326 248 1490 294 M-80 648C201 690 352 581 488 493S678 427 805 457 1040 458 1150 350 1341 280 1490 325"
        initial={reduced ? false : { pathLength: .7 }} animate={{ pathLength: 1 }} transition={{ duration: reduced ? 0 : .55, ease }} />
      <path d="M135 122h28m-14-14v28m1081 411h28m-14-14v28M149 122H1244V547H149Z" strokeDasharray="2 8" />
    </svg>
    <div className="hero-content frame">
      <p className="label hero-location">{t('eyebrow')}</p>
      <h1 className="echo" key={language}>
        {layers.map((layer) => reduced
          ? <span key={layer} className={'echo-static layer-' + layer} aria-hidden="true">{t('headline')}</span>
          : <EchoLayer key={layer} layer={layer} progress={scrollYProgress} direction={direction} text={t('headline')} />)}
        <span className="echo-front">{t('headline')}</span>
      </h1>
      <p className="hero-subtitle">{t('subtitle')}</p>
      <a className="button hero-demo" href="/workspace">{t('demo')}<ArrowDownRight className="directional" size={18} aria-hidden="true" /></a>
    </div>
  </section>;
}
