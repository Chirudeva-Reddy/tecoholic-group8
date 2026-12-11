import { LazyMotion, MotionConfig } from 'motion/react';
import { useEffect, useRef, useState } from 'react';
import { copy, type Language } from './copy';
import { workspaceCopy, type WorkspaceTranslate } from './components/workspace/copy';
import { ChatComposer } from './components/workspace/ChatComposer';
import { ChatThread, type Starter } from './components/workspace/ChatThread';
import { ContextRail, exampleProduct, maxDelay, maxSafety, type Parameters } from './components/workspace/ContextRail';
import { Governance } from './components/workspace/Governance';
import { governanceStatus } from './components/workspace/escalation';
import { post, requestJson, RequestError, type Evidence, type Product, type Scenario } from './components/workspace/api';
import type { Decision, Turn } from './components/workspace/conversation';
import './components/workspace/workspace.css';

const motionFeatures = () => import('./components/motionFeatures').then(({ default: features }) => features);

export function Workspace({ language }: { language: Language }) {
  return <MotionConfig reducedMotion="user"><LazyMotion features={motionFeatures} strict>
    <WorkspaceContent language={language} />
  </LazyMotion></MotionConfig>;
}

function validNumber(value: string, max: number): boolean {
  return value.trim() !== '' && Number.isFinite(Number(value)) && Number(value) >= 0 && Number(value) <= max;
}

function WorkspaceContent({ language }: { language: Language }) {
  const [products, setProducts] = useState<Product[]>([]);
  const [productState, setProductState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [productRequest, setProductRequest] = useState<number>(0);
  const [parameters, setParameters] = useState<Parameters>({ product: '', delay: '', safety: '' });
  const [question, setQuestion] = useState<string>('');
  const [turns, setTurns] = useState<Turn[]>([]);
  const [contextOpen, setContextOpen] = useState<boolean>(() => window.matchMedia('(min-width: 901px)').matches);
  const [announcement, setAnnouncement] = useState<keyof typeof workspaceCopy | null>(null);
  const nextId = useRef<number>(0);
  const input = useRef<HTMLTextAreaElement>(null);
  const list = useRef<HTMLOListElement>(null);
  const t: WorkspaceTranslate = (key) => workspaceCopy[key][language === 'ar' ? 1 : 0];
  const number = new Intl.NumberFormat(language === 'ar' ? 'ar-AE' : 'en-AE', { maximumFractionDigits: 2 });
  const selectedProduct = products.find((item) => item.id === parameters.product);
  const canLoadExample = productState === 'ready' && products.some((item) => item.id === exampleProduct);
  const missing = [
    selectedProduct ? null : t('product'),
    validNumber(parameters.delay, maxDelay) ? null : t(parameters.delay === '' ? 'delay' : 'validDelay'),
    validNumber(parameters.safety, maxSafety) ? null : t(parameters.safety === '' ? 'safety' : 'validSafety'),
  ].filter((label): label is string => label !== null);

  useEffect(() => {
    const controller = new AbortController();
    requestJson<Product[]>('/api/products', { signal: controller.signal })
      .then((items) => { setProducts(items); setProductState('ready'); })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          console.error(error);
          setProductState('error');
        }
      });
    return () => controller.abort();
  }, [productRequest]);

  useEffect(() => {
    list.current?.lastElementChild?.scrollIntoView({ block: 'start', behavior: 'instant' });
  }, [turns.length]);

  function loadStarter(starter: Starter): void {
    if (starter === 'jebel') {
      if (!canLoadExample) return;
      setParameters({ product: exampleProduct, delay: '7', safety: '0' });
      setQuestion(t('exampleQuestion'));
    } else {
      setParameters({ product: '', delay: '', safety: '' });
      setContextOpen(true);
      setQuestion(t(starter === 'jafza' ? 'jafzaQuestion' : 'hormuzQuestion'));
    }
    input.current?.focus();
  }

  function openContext(): void {
    setContextOpen(true);
    document.getElementById('context-toggle')?.focus();
  }

  async function analyze(turn: Turn): Promise<void> {
    setAnnouncement('analyzing');
    try {
      const evidence = await requestJson<Evidence>('/api/evidence', post(turn.scenario));
      setTurns((current) => current.map((item) => item.id === turn.id
        ? { ...item, phase: 'ready', evidence, plan: { phase: 'idle' } }
        : item));
      setAnnouncement('evidenceReady');
    } catch (error: unknown) {
      console.error(error);
      setTurns((current) => current.map((item) => item.id === turn.id ? { ...item, phase: 'error' } : item));
      setAnnouncement('error');
    }
  }

  function send(): void {
    if (!question.trim()) return;
    if (!selectedProduct || missing.length) {
      openContext();
      return;
    }
    const scenario: Scenario = {
      product: selectedProduct.id,
      question: question.trim(),
      delay: Number(parameters.delay),
      safety_stock: Number(parameters.safety),
    };
    const turn: Turn = { id: ++nextId.current, scenario, productName: selectedProduct.name, phase: 'loading' };
    setTurns((current) => [...current, turn]);
    setQuestion('');
    input.current?.focus({ preventScroll: true });
    if (window.matchMedia('(max-width: 900px)').matches) setContextOpen(false);
    void analyze(turn);
  }

  function retry(turn: Turn): void {
    if (turn.phase !== 'error') return;
    setTurns((current) => current.map((item) => item.id === turn.id ? { ...item, phase: 'loading' } : item));
    void analyze(turn);
  }

  async function draft(turn: Turn): Promise<void> {
    if (turn.phase !== 'ready' || !['idle', 'error'].includes(turn.plan.phase)) return;
    setTurns((current) => current.map((item) => item.id === turn.id && item.phase === 'ready'
      ? { ...item, plan: { phase: 'loading' } } : item));
    setAnnouncement('planPending');
    try {
      const { answer } = await requestJson<{ answer: string }>('/api/plan', post({ ...turn.scenario, language }));
      setTurns((current) => current.map((item) => item.id === turn.id && item.phase === 'ready'
        ? { ...item, plan: { phase: 'ready', answer, language, reviews: {} } } : item));
      setAnnouncement('planReady');
    } catch (error: unknown) {
      const unavailable = error instanceof RequestError && error.status === 503;
      if (!unavailable) console.error(error);
      setTurns((current) => current.map((item) => item.id === turn.id && item.phase === 'ready'
        ? { ...item, plan: { phase: 'error', unavailable } } : item));
      setAnnouncement(unavailable ? 'missing' : 'serviceError');
    }
  }

  function review(id: number, line: number, decision: Decision): void {
    setTurns((current) => current.map((turn) => turn.id === id && turn.phase === 'ready' && turn.plan.phase === 'ready'
      ? { ...turn, plan: { ...turn.plan, reviews: { ...turn.plan.reviews, [line]: decision } } }
      : turn));
  }

  return <main id="main" className="workspace frame" tabIndex={-1}>
    <div className="workspace-heading"><h1>{t('title')}</h1></div>
    <div className="workspace-grid">
      <ContextRail t={t} synthetic={copy.synthetic[language]} products={products} productState={productState}
        parameters={parameters} onParameters={setParameters} loadExample={() => loadStarter('jebel')}
        open={contextOpen} onOpen={setContextOpen} status={governanceStatus(turns.at(-1))}
        retryProducts={() => { setProductState('loading'); setProductRequest((request) => request + 1); }} />
      <div className="workspace-conversation">
        <ChatThread t={t} intro={t('intro')} synthetic={copy.synthetic[language]} turns={turns} number={number}
          canLoadExample={canLoadExample} list={list} onStarter={loadStarter} onRetry={retry}
          onDraft={(turn) => void draft(turn)} onReview={review} />
        <ChatComposer t={t} input={input} question={question} onQuestion={setQuestion} missing={missing}
          disabled={!question.trim() || productState !== 'ready'} onContext={openContext} onSend={send} />
      </div>
    </div>
    <Governance language={language} t={t} />
    <p className="workspace-sr-only" role="status" aria-live="polite">{announcement && t(announcement)}</p>
  </main>;
}
