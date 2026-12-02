import { useEffect, useState, type FormEvent } from 'react';
import { copy, type Language } from './copy';

interface Product { id: string; name: string }
interface Scenario { product: string; question: string; delay: number; safety_stock: number }
interface Evidence {
  product: Product;
  as_of: string;
  stock: number;
  daily_demand: number;
  inventory: { days_until_stockout: number; stock_at_arrival: number; shortage_units: number };
  passages: { citation: string; text: string }[];
  suppliers: string[];
  excluded_passages: number;
}

const labels = {
  title: ['Disruption workspace', 'مساحة تحليل الاضطرابات'],
  product: ['Product', 'المنتج'],
  select: ['Select a product', 'اختر منتجًا'],
  question: ['Describe the disruption', 'صِف الاضطراب'],
  delay: ['Days until delayed shipment arrives', 'الأيام المتبقية لوصول الشحنة المتأخرة'],
  safety: ['Safety stock (units)', 'مخزون الأمان (بالوحدات)'],
  evidence: ['Analyze disruption', 'حلّل الاضطراب'],
  loading: ['Loading…', 'جارٍ التحميل…'],
  results: ['Inventory exposure', 'مخاطر المخزون'],
  passages: ['Policy and contract excerpts', 'مقتطفات من السياسات والعقود'],
  noPassages: ['No matching excerpts. Check the source documents before making policy claims.', 'لا توجد مقتطفات مطابقة. راجع المستندات الأصلية قبل استخلاص نتائج بشأن السياسات.'],
  filtered: ['The safety filter excluded one or more excerpts.', 'استبعد فحص السلامة مقتطفًا واحدًا أو أكثر.'],
  suppliers: ['Supplier candidates', 'المورّدون المحتملون'],
  noSuppliers: ['No matching supplier listings.', 'لا توجد سجلات مطابقة للمورّدين.'],
  availability: ['Confirm stock, price, and lead time with the supplier.', 'تحقّق من المخزون والسعر والمهلة مع المورّد.'],
  snapshot: ['Inventory snapshot', 'تاريخ بيانات المخزون'],
  plan: ['Draft plan with Foundry', 'أنشئ مسودة خطة عبر Foundry'],
  planTitle: ['Recovery plan', 'خطة التعافي'],
  approval: ['Recommendations require planner review and approval.', 'تتطلّب التوصيات مراجعة المخطّط وموافقته.'],
  missing: ['Configure Microsoft Foundry on the server to draft a plan.', 'اضبط Microsoft Foundry على الخادم لإنشاء مسودة الخطة.'],
  error: ['Request failed. Check the server or try again.', 'تعذّر تنفيذ الطلب. تحقّق من الخادم أو حاول مجددًا.'],
  retry: ['Reload products', 'أعد تحميل المنتجات'],
  example: ['Load Jebel Ali example', 'حمّل مثال جبل علي'],
  exampleQuestion: ['Our Jebel Ali shipment of UHT milk is delayed. What inventory and contract risks should we review?', 'تأخّرت شحنة الحليب المعقّم إلى جبل علي. ما مخاطر المخزون والعقد التي ينبغي مراجعتها؟'],
} as const;

class RequestError extends Error {
  readonly status: number;

  constructor(status: number) {
    super('Workspace API returned HTTP ' + status);
    this.status = status;
  }
}

async function requestJson<T>(path: string, options: RequestInit): Promise<T> {
  const response: Response = await fetch(path, options);
  if (!response.ok) throw new RequestError(response.status);
  return await response.json() as T;
}

function post(body: Scenario | (Scenario & { language: Language })): RequestInit {
  return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
}

export function Workspace({ language }: { language: Language }) {
  const [products, setProducts] = useState<Product[]>([]);
  const [productState, setProductState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [productRequest, setProductRequest] = useState<number>(0);
  const [product, setProduct] = useState<string>('');
  const [question, setQuestion] = useState<string>('');
  const [delay, setDelay] = useState<string>('');
  const [safety, setSafety] = useState<string>('');
  const [result, setResult] = useState<{ scenario: Scenario; evidence: Evidence } | null>(null);
  const [answer, setAnswer] = useState<string>('');
  const [pending, setPending] = useState<'evidence' | 'plan' | null>(null);
  const [failure, setFailure] = useState<'error' | 'missing' | null>(null);
  const t = (key: keyof typeof labels): string => labels[key][language === 'ar' ? 1 : 0];
  const common = (key: keyof typeof copy): string => copy[key][language];
  const number: Intl.NumberFormat = new Intl.NumberFormat(language === 'ar' ? 'ar-AE' : 'en-AE', { maximumFractionDigits: 2 });

  useEffect(() => {
    const controller: AbortController = new AbortController();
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

  async function analyze(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const scenario: Scenario = { product, question: question.trim(), delay: Number(delay), safety_stock: Number(safety) };
    setPending('evidence');
    setFailure(null);
    setResult(null);
    setAnswer('');
    try {
      const evidence: Evidence = await requestJson<Evidence>('/api/evidence', post(scenario));
      setResult({ scenario, evidence });
    } catch (error: unknown) {
      console.error(error);
      setFailure('error');
    } finally {
      setPending(null);
    }
  }

  async function draftPlan(scenario: Scenario): Promise<void> {
    setPending('plan');
    setFailure(null);
    setAnswer('');
    try {
      const plan = await requestJson<{ answer: string }>('/api/plan', post({ ...scenario, language }));
      setAnswer(plan.answer);
    } catch (error: unknown) {
      console.error(error);
      setFailure(error instanceof RequestError && error.status === 503 ? 'missing' : 'error');
    } finally {
      setPending(null);
    }
  }

  const evidence: Evidence | undefined = result?.evidence;

  return <main id="main" className="workspace frame" tabIndex={-1}>
    <h1>{t('title')}</h1>
    <p>{common('workspaceIntro')}</p>
    <div className="workspace-grid">
      <form onSubmit={(event) => void analyze(event)} className="workspace-form">
        <p className="label">{common('synthetic')}</p>
        {productState === 'loading' && <p role="status">{t('loading')}</p>}
        {productState === 'error' && <>
          <p role="alert">{t('error')}</p>
          <button type="button" className="button" onClick={() => {
            setProductState('loading');
            setProductRequest(productRequest + 1);
          }}>{t('retry')}</button>
        </>}
        <fieldset disabled={productState !== 'ready' || pending !== null}>
          <button type="button" className="example-link" disabled={!products.some((item) => item.id === 'PRD-011')} onClick={() => {
            setProduct('PRD-011');
            setQuestion(t('exampleQuestion'));
            setDelay('7');
            setSafety('0');
          }}>{t('example')}</button>
          <label>{t('product')}<select required value={product} onChange={(event) => setProduct(event.target.value)}>
            <option value="">{t('select')}</option>
            {products.map((item) => <option value={item.id} key={item.id}>{item.name} ({item.id})</option>)}
          </select></label>
          <label>{t('question')}<textarea required dir="auto" rows={4} maxLength={2000} value={question}
            onChange={(event) => setQuestion(event.target.value)} /></label>
          <div className="workspace-numbers">
            <label>{t('delay')}<input required type="number" min={0} max={365} step="any" value={delay}
              onChange={(event) => setDelay(event.target.value)} /></label>
            <label>{t('safety')}<input required type="number" min={0} max={1000000} step="any" value={safety}
              onChange={(event) => setSafety(event.target.value)} /></label>
          </div>
          <button type="submit" className="button workspace-primary" disabled={!question.trim()}>{t('evidence')}</button>
        </fieldset>
      </form>
      <div className="workspace-results" aria-busy={pending !== null}>
        {pending && <p role="status">{t('loading')}</p>}
        {failure && <p role="alert">{t(failure)}</p>}
        {evidence && result && <>
          <section aria-labelledby="workspace-results-title">
            <h2 id="workspace-results-title">{t('results')}</h2>
            <p><bdi>{evidence.product.name}</bdi> · {t('snapshot')} <bdi>{evidence.as_of}</bdi></p>
            <p>{common('stock')}: {number.format(evidence.stock)} · {common('demand')}: {number.format(evidence.daily_demand)}</p>
            <dl className="metrics">
              <div><dt>{common('cover')}</dt><dd>{number.format(evidence.inventory.days_until_stockout)}</dd></div>
              <div><dt>{common('arrival')}</dt><dd>{number.format(evidence.inventory.stock_at_arrival)}</dd></div>
              <div><dt>{common('shortage')}</dt><dd>{number.format(evidence.inventory.shortage_units)}</dd></div>
            </dl>
          </section>
          <section><h2>{t('passages')}</h2>
            {evidence.excluded_passages > 0 && <p>{t('filtered')}</p>}
            {evidence.passages.length === 0 && <p>{t('noPassages')}</p>}
            {evidence.passages.map((passage) => <details key={passage.citation + passage.text}>
              <summary><bdi>{passage.citation}</bdi></summary><p dir="auto">{passage.text}</p>
            </details>)}
          </section>
          <section><h2>{t('suppliers')}</h2>
            {evidence.suppliers.length > 0
              ? <><p>{t('availability')}</p><ul>{evidence.suppliers.map((supplier) => <li key={supplier} dir="auto">{supplier}</li>)}</ul></>
              : <p>{t('noSuppliers')}</p>}
          </section>
          <section><h2>{t('planTitle')}</h2><p>{t('approval')}</p>
            <button type="button" className="button" disabled={pending !== null} onClick={() => void draftPlan(result.scenario)}>{t('plan')}</button>
            {answer && <p className="plan-text" dir="auto">{answer}</p>}
          </section>
        </>}
      </div>
    </div>
  </main>;
}
