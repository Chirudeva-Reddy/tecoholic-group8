import { m, useReducedMotion } from 'motion/react';
import type { Language, Translate } from '../copy';
import { DisruptionPreview } from './DisruptionPreview';

interface MediaProps {
  name: 'terminal' | 'yard' | 'hormuz';
  alt: string;
  caption: string;
}

function ShowcaseMedia({ name, alt, caption }: MediaProps) {
  const reduced = useReducedMotion();
  return <m.figure className={'showcase-media ' + name}
    initial="hidden" whileInView="visible" viewport={{ once: true, amount: .25 }}>
    <m.div className="media-mask" variants={{
      hidden: { clipPath: reduced ? 'inset(0)' : 'inset(0 0 14% 0)' },
      visible: { clipPath: 'inset(0)' },
    }} transition={{ duration: reduced ? 0 : .85, ease: [.22, 1, .36, 1] }}>
      <img src={import.meta.env.BASE_URL + 'media/' + name + '.webp'} alt={alt} width={name === 'terminal' ? 1480 : 627} height={name === 'terminal' ? 833 : 1254} loading="lazy" decoding="async" />
      <svg className="media-marker" viewBox="0 0 44 44" aria-hidden="true">
        <m.path d="M2 18V2H18M27 42H42V27" variants={{
          hidden: { pathLength: reduced ? 1 : 0 }, visible: { pathLength: 1 },
        }} transition={{ duration: reduced ? 0 : .85 }} />
        <circle cx="22" cy="22" r="5" />
      </svg>
    </m.div>
    <figcaption>{caption}</figcaption>
  </m.figure>;
}

export function ShowcaseSection({ t, language }: { t: Translate; language: Language }) {
  return <section className="showcase frame" aria-labelledby="showcase-title">
    <div className="section-heading"><h2 id="showcase-title">{t('context')}</h2></div>
    <DisruptionPreview t={t} language={language} />
    <div className="showcase-heading"><h3>{t('mediaTitle')}</h3><p>{t('imagery')}</p></div>
    <div className="showcase-grid">
      <ShowcaseMedia name="terminal" alt={t('portAlt')} caption={t('port')} />
      <ShowcaseMedia name="yard" alt={t('yardAlt')} caption={t('yard')} />
      <ShowcaseMedia name="hormuz" alt={t('straitAlt')} caption={t('strait')} />
    </div>
  </section>;
}
