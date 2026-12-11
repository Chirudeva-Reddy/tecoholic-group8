import { CaretDown, ShieldCheck } from '@phosphor-icons/react';
import type { KeyboardEvent } from 'react';
import type { WorkspaceTranslate } from './copy';
import type { Product } from './api';
import type { GovernanceStatus } from './escalation';

export interface Parameters {
  product: string;
  delay: string;
  safety: string;
}

export const maxDelay = 365;
export const maxSafety = 1_000_000;
export const exampleProduct = 'PRD-011';

export function dismissDisclosure(event: KeyboardEvent<HTMLDetailsElement>): void {
  if (event.key === 'Escape' && event.currentTarget.open && !event.defaultPrevented) {
    event.preventDefault();
    event.currentTarget.open = false;
    event.currentTarget.querySelector('summary')?.focus();
  }
}

interface ContextRailProps {
  t: WorkspaceTranslate;
  synthetic: string;
  products: Product[];
  productState: 'loading' | 'ready' | 'error';
  retryProducts: () => void;
  parameters: Parameters;
  onParameters: (value: Parameters) => void;
  loadExample: () => void;
  open: boolean;
  onOpen: (value: boolean) => void;
  status: GovernanceStatus;
}

export function ContextRail({
  t, synthetic, products, productState, retryProducts, parameters, onParameters, loadExample, open, onOpen, status,
}: ContextRailProps) {
  const { product, delay, safety } = parameters;
  return <aside className="workspace-rail" aria-label={t('context')}>
    <details id="scenario-context" open={open} onToggle={(event) => onOpen(event.currentTarget.open)}
      onKeyDown={dismissDisclosure}>
      <summary id="context-toggle"><h2>{t('context')}</h2><CaretDown size={16} aria-hidden="true" /></summary>
      <div className="workspace-context-body">
        {productState === 'loading' && <div className="workspace-skeleton" role="status">
          <span className="workspace-sr-only">{t('loading')}</span>
          <span /><span /><span />
        </div>}
        {productState === 'error' && <div className="workspace-notice">
          <p role="alert">{t('error')}</p>
          <button type="button" className="workspace-link" onClick={retryProducts}>{t('retry')}</button>
        </div>}
        {productState === 'ready' && <div className="workspace-fields">
          <label>{t('product')}<select id="scenario-product" value={product}
              onChange={(event) => onParameters({ ...parameters, product: event.target.value })}>
            <option value="">{t('select')}</option>
            {products.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.id})</option>)}
          </select></label>
          <label>{t('delay')}<input type="number" min={0} max={maxDelay} step="any" inputMode="decimal" value={delay}
            onChange={(event) => onParameters({ ...parameters, delay: event.target.value })} /></label>
          <label>{t('safety')}<input type="number" min={0} max={maxSafety} step="any" inputMode="decimal" value={safety}
            onChange={(event) => onParameters({ ...parameters, safety: event.target.value })} /></label>
          <button type="button" className="workspace-link" disabled={!products.some((item) => item.id === exampleProduct)}
            onClick={loadExample}>{t('example')}</button>
        </div>}
      </div>
    </details>
    <div className="workspace-rail-meta">
      <span className={'workspace-status workspace-status--' + status} role="status"><ShieldCheck size={16} aria-hidden="true" />{t(status)}</span>
      <span className="label workspace-synthetic">{synthetic}</span>
    </div>
  </aside>;
}
