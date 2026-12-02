import { ArrowDownRight, ArrowUpRight, ChartBar, GitBranch, ShieldCheck, GithubLogo } from '@phosphor-icons/react';
import { useEffect, useState, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import { copy, type Language } from './copy';
import { Workspace } from './workspace';
import '@fontsource/ibm-plex-sans-arabic/arabic-400.css';
import '@fontsource/ibm-plex-sans-arabic/arabic-700.css';
import '@fontsource/playfair-display/latin-500-italic.css';
import './style.css';

type CopyKey = keyof typeof copy;
type Translate = (key: CopyKey) => string;
const repository = 'https://github.com/Chirudeva-Reddy/tecoholic-group8';
const navigation: readonly (readonly [CopyKey, string])[] = [
  ['telemetry', '#telemetry'], ['topology', '#topology'], ['workflow', '#workflow'], ['intelligence', '#intelligence'],
];
const modules = [
  { title: 'visibility', body: 'visibilityBody', cta: 'compare', href: '/workspace', Icon: ChartBar },
  { title: 'evidence', body: 'evidenceBody', cta: 'inspect', href: '/workspace', Icon: GitBranch },
  { title: 'review', body: 'reviewBody', cta: 'approvals', href: '#planner-review', Icon: ShieldCheck },
] as const;

function EchoHeadline({ text }: { text: string }) {
  return <h1 className="echo">
    {[4, 3, 2, 1].map((layer: number) => <span className={'echo-layer layer-' + layer} key={layer} aria-hidden="true">{text}</span>)}
    <span className="echo-front">{text}</span>
  </h1>;
}

interface MediaProps {
  name: string;
  alt: string;
  caption: string;
  shape: 'wide' | 'pill' | 'circle';
}

function ShowcaseMedia({ name, alt, caption, shape }: MediaProps) {
  return <figure className={'showcase-media ' + shape}>
    <div className="media-mask">
      <img src={import.meta.env.BASE_URL + 'media/' + name + '.webp'} alt={alt} loading="lazy" decoding="async" />
    </div>
    <figcaption>{caption}</figcaption>
  </figure>;
}

function Brand({ language }: { language: Language }) {
  return <span className="brand"><span className="brand-mark" aria-hidden="true" />{language === 'ar' ? 'مسار' : 'MASAR'}</span>;
}

function App() {
  const [language, setLanguage] = useState<Language>(() => localStorage.getItem('masar-language') === 'ar' ? 'ar' : 'en');
  const [menuOpen, setMenuOpen] = useState<boolean>(false);
  const t: Translate = (key) => copy[key][language];
  const workspace: boolean = window.location.pathname.replace(/\/$/, '') === '/workspace';
  const arabic: boolean = language === 'ar';
  const arrow: ReactNode = <ArrowUpRight className="directional" aria-hidden="true" size={18} />;

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = arabic ? 'rtl' : 'ltr';
    document.title = workspace ? (arabic ? 'مساحة تحليل الاضطرابات | مسار' : 'Disruption workspace | Masar') : arabic ? 'مسار | مساعد التعامل مع اضطرابات سلاسل الإمداد' : 'Masar | UAE Supply Chain Disruption Copilot';
    localStorage.setItem('masar-language', language);
  }, [language, arabic, workspace]);

  return <>
    <a className="skip" href="#main">{t('skip')}</a>
    <header className="header" onKeyDown={(event) => {
      if (event.key === 'Escape' && menuOpen) {
        setMenuOpen(false);
        document.getElementById('menu-toggle')?.focus();
      }
    }}>
      <div className="header-inner frame">
        <a href={workspace ? '/' : '#top'} aria-label={t('home')}><Brand language={language} /></a>
        <nav id="main-navigation" aria-label={t('navigation')} className={menuOpen ? 'is-open' : ''}>
          {navigation.map(([label, href]) => <a key={label} href={workspace ? '/' + href : href} onClick={() => setMenuOpen(false)}>{t(label)}</a>)}
        </nav>
        <div className="header-actions">
          <button className="locale" type="button" lang={arabic ? 'en' : 'ar'}
            onClick={() => setLanguage(arabic ? 'en' : 'ar')}>{arabic ? 'English' : 'العربية'}</button>
          {!workspace && <a className="button header-demo" href="/workspace">{t('demo')}{arrow}</a>}
          <button className="menu-toggle" id="menu-toggle" type="button" aria-controls="main-navigation" aria-expanded={menuOpen}
            onClick={() => setMenuOpen(!menuOpen)}>{t('menu')}</button>
        </div>
      </div>
    </header>
    {workspace ? <Workspace language={language} /> : <main id="main" tabIndex={-1}>
      <section id="top" className="hero frame">
        <div className="hero-content">
          <p className="label hero-location">{t('eyebrow')}</p>
          <EchoHeadline text={t('headline')} />
          <p className="hero-subtitle">{t('subtitle')}</p>
          <a className="button hero-demo" href="/workspace">{t('demo')}<ArrowDownRight className="directional" size={18} aria-hidden="true" /></a>
        </div>
      </section>
      <section id="telemetry" className="narrative frame" aria-label={t('context')}>
        <p className="thesis">{t('quoteStart')}{t('quoteArabicLead')}<em>{t('quoteAccent')}</em>{t('quoteEnd')}</p>
        <div className="principles">
          {modules.map(({ title, body }) => <article key={title} id={title === 'review' ? 'planner-review' : undefined}><h2>{t(title)}</h2><p>{t(body)}</p></article>)}
        </div>
      </section>
      <section id="topology" className="showcase frame" aria-labelledby="showcase-title">
        <div className="section-heading"><h2 id="showcase-title">{t('context')}</h2><p>{t('imagery')}</p></div>
        <div className="showcase-grid">
          <ShowcaseMedia name="terminal" alt={t('portAlt')} caption={t('port')} shape="wide" />
          <ShowcaseMedia name="yard" alt={t('yardAlt')} caption={t('yard')} shape="pill" />
          <ShowcaseMedia name="hormuz" alt={t('straitAlt')} caption={t('strait')} shape="circle" />
          <section className="simulation workflow-preview" id="workflow">
            <h3>{t('scenario')}</h3>
            <p>{t('workspaceIntro')}</p>
            <a className="button" href="/workspace">{t('demo')}{arrow}</a>
          </section>
        </div>
      </section>
      <section id="intelligence" className="capabilities frame" aria-labelledby="modules-title">
        <h2 id="modules-title">{t('modules')}</h2>
        <div className="modules">
          {modules.map(({ title, cta, href, Icon }) => <a className="module" key={title} href={href}>
            <span className="module-icon"><Icon size={30} weight="thin" aria-hidden="true" /></span>
            <h3>{t(title)}</h3>
            <span className="module-link">{t(cta)}{arrow}</span>
          </a>)}
        </div>
      </section>
    </main>}
    <footer className="footer"><div className="footer-inner frame">
      <div><a href={workspace ? '/' : '#top'} aria-label={t('home')}><Brand language={language} /></a><p>{t('footerDescription')}</p></div>
      <div><h2>{t('architecture')}</h2>
        <a href={repository + '/blob/main/src/supplychain_copilot/tools/inventory.py'}>{t('tools')}</a>
        <a href={repository + '/blob/main/src/supplychain_copilot/rag/retrieval.py'}>{t('retrieval')}</a>
      </div>
      <div><h2>{t('resources')}</h2><a href={repository + '/blob/main/eval/datasets/local_baseline.json'}>{t('evaluation')}</a>
        <a href="/workspace">{t('demo')}</a>
      </div>
      <div><h2>{t('project')}</h2><p>{t('capstone')}</p>
        <a className="repo" href={repository}><GithubLogo size={20} aria-hidden="true" />{t('repository')}</a>
      </div>
    </div></footer>
  </>;
}

const root = document.getElementById('root');
if (!root) throw new Error('Missing Masar application root.');
createRoot(root).render(<App />);
