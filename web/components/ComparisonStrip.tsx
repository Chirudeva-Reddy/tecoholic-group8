import type { CopyKey, Translate } from '../copy';

const rows: readonly (readonly [CopyKey, CopyKey, CopyKey])[] = [
  ['comparisonScope', 'masarScope', 'oracleScope'],
  ['comparisonEvidence', 'masarEvidence', 'oracleEvidence'],
  ['comparisonDecision', 'masarDecision', 'oracleDecision'],
];

export function ComparisonStrip({ t }: { t: Translate }) {
  return <section className="comparison frame" aria-labelledby="comparison-title">
    <div className="section-heading"><h2 id="comparison-title">{t('comparisonTitle')}</h2></div>
    <table className="comparison-table" aria-labelledby="comparison-title">
      <thead><tr><td /><th scope="col">{t('brand')}</th><th scope="col"><bdi>Oracle Fusion Cloud 26B</bdi></th></tr></thead>
      <tbody>{rows.map(([label, masar, oracle]) => <tr key={label}>
        <th scope="row">{t(label)}</th><td>{t(masar)}</td><td>{t(oracle)}</td>
      </tr>)}</tbody>
    </table>
    <p className="comparison-note"><a href="https://docs.oracle.com/en/cloud/saas/readiness/scm/26b/inv26b/26B-inventory-wn-f43055.htm">{t('oracleSource')}</a></p>
  </section>;
}
