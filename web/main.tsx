import { LazyMotion, MotionConfig } from 'motion/react';
import { GithubLogo } from '@phosphor-icons/react';
import { lazy, Suspense, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { copy, type CopyKey, type Language, type Translate } from './copy';
import { Landing } from './components/Landing';
import '@fontsource/ibm-plex-sans-arabic/arabic-400.css';
import '@fontsource/ibm-plex-sans-arabic/arabic-700.css';
import '@fontsource/playfair-display/latin-500-italic.css';
import './style.css';

const loadMotionFeatures = () => import('./components/motionFeatures').then(({ default: features }) => features);
const Workspace = lazy(() => import('./workspace').then(({ Workspace }) => ({ default: Workspace })));
const repository = 'https://github.com/Chirudeva-Reddy/tecoholic-group8';
const navigation: readonly (readonly [CopyKey, string])[] = [
  ['telemetry', '#telemetry'], ['topology', '#topology'], ['workflow', '#workflow'], ['intelligence', '#intelligence'],
];
function Brand({ language }: { language: Language }) {
  return <span className="brand"><span className="brand-mark" aria-hidden="true" />{language === 'ar' ? 'مسار' : 'MASAR'}</span>;
}

const initialLanguage: Language = localStorage.getItem('masar-language') === 'ar' ? 'ar' : 'en';
const workspace: boolean = window.location.pathname.replace(/\/$/, '') === '/workspace';

function App() {
  const [language, setLanguage] = useState<Language>(initialLanguage);
  const [menuOpen, setMenuOpen] = useState<boolean>(false);
  const t: Translate = (key) => copy[key][language];
  const arabic: boolean = language === 'ar';

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = arabic ? 'rtl' : 'ltr';
    document.title = workspace ? (arabic ? 'مساحة تحليل الاضطرابات | مسار' : 'Disruption workspace | Masar') : arabic ? 'مسار | مساعد التعامل مع اضطرابات سلاسل الإمداد' : 'Masar | UAE Supply Chain Disruption Copilot';
    localStorage.setItem('masar-language', language);
  }, [language, arabic, workspace]);

  return <div className={workspace ? 'workspace-page' : 'landing-page'}>
    <a className="skip" href="#main">{t('skip')}</a>
    <header className="header" onKeyDown={(event) => {
      if (event.key === 'Escape' && menuOpen) {
        setMenuOpen(false);
        document.getElementById('menu-toggle')?.focus();
      }
    }}>
      <div className="header-inner frame">
        <a href={workspace ? '/' : '#top'} aria-label={t('home')}><Brand language={language} /></a>
        {!workspace && <nav id="main-navigation" aria-label={t('navigation')} className={menuOpen ? 'is-open' : ''}>
          {navigation.map(([label, href]) => <a key={label} href={href} onClick={() => setMenuOpen(false)}>{t(label)}</a>)}
        </nav>}
        <div className="header-actions">
          <button className="locale" type="button" lang={arabic ? 'en' : 'ar'}
            onClick={() => setLanguage(arabic ? 'en' : 'ar')}>{arabic ? 'English' : 'العربية'}</button>
          {!workspace && <button className="menu-toggle" id="menu-toggle" type="button" aria-controls="main-navigation" aria-expanded={menuOpen}
            onClick={() => setMenuOpen(!menuOpen)}>{t('menu')}</button>}
        </div>
      </div>
    </header>
    {workspace ? <Suspense fallback={<main id="main" className="workspace frame" tabIndex={-1} aria-busy="true">
      <p role="status">{t('workspaceLoading')}</p>
    </main>}><Workspace language={language} /></Suspense> : <Landing t={t} language={language} />}
    {!workspace && <footer className="footer"><div className="footer-inner frame">
      <div><a href="#top" aria-label={t('home')}><Brand language={language} /></a><p>{t('footerDescription')}</p></div>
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
    </div></footer>}
  </div>;
}

const root = document.getElementById('root');
if (!root) throw new Error('Missing Masar application root.');
const appRoot = createRoot(root);
if (workspace) {
  appRoot.render(<App />);
} else {
  document.documentElement.lang = initialLanguage;
  document.documentElement.dir = initialLanguage === 'ar' ? 'rtl' : 'ltr';
  appRoot.render(<MotionConfig reducedMotion="user"><LazyMotion features={loadMotionFeatures} strict><App /></LazyMotion></MotionConfig>);
}
