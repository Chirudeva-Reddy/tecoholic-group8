import { CaretDown, ShieldCheck } from '@phosphor-icons/react';
import type { Language } from '../../copy';
import type { WorkspaceTranslate } from './copy';
import { dismissDisclosure } from './ContextRail';

export function Governance({ language, t }: { language: Language; t: WorkspaceTranslate }) {
  return <details className="workspace-disclosure workspace-governance" onKeyDown={dismissDisclosure}>
    <summary><ShieldCheck size={18} aria-hidden="true" />{t('governance')}<CaretDown size={16} aria-hidden="true" /></summary>
    <dl>
      <div><dt>{t('oversight')}</dt><dd>{t('oversightDetail')}</dd></div>
      <div>
        <dt><a href="https://ai.gov.ae/publications/">{t('charter')}</a></dt>
        <dd>{t('charterDetail')}</dd>
      </div>
      <div>
        <dt><a href={language === 'ar'
          ? 'https://u.ae/ar/about-the-uae/digital-uae/data/data-protection-laws'
          : 'https://u.ae/en/about-the-uae/digital-uae/data/data-protection-laws'}>{t('pdpl')}</a></dt>
        <dd>{t('pdplDetail')}</dd>
      </div>
    </dl>
  </details>;
}
