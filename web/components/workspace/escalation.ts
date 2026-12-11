import type { WorkspaceTranslate } from './copy';
import { actionText, draftLines, type Decision, type Turn } from './conversation';

type ReadyTurn = Extract<Turn, { phase: 'ready' }>;
type Rule = 'stockoutRule' | 'policyRule' | 'securityRule' | 'signOff' | 'serviceRule' | 'plannerEscalation';
export type GovernanceStatus = 'monitoring' | 'approvalRequired' | 'escalationTriggered';

export function reviewLabel(decision: Decision | undefined): 'signedOff' | 'onHold' | 'escalated' | 'unreviewed' {
  if (decision === 'approve') return 'signedOff';
  if (decision === 'hold') return 'onHold';
  if (decision === 'escalate') return 'escalated';
  return 'unreviewed';
}

export function escalationRules({ evidence, scenario, plan }: ReadyTurn): Rule[] {
  const { shortage_units, days_until_stockout } = evidence.inventory;
  const rules: Rule[] = [];
  if (shortage_units > 0 || days_until_stockout <= scenario.delay) rules.push('stockoutRule');
  if (evidence.passages.length === 0) rules.push('policyRule');
  if (evidence.excluded_passages > 0) rules.push('securityRule');
  if (plan.phase === 'ready') {
    const reviews = plan.reviews;
    if (draftLines(plan.answer).some((line, index) => actionText(line) && reviews[index] !== 'approve')) rules.push('signOff');
    if (Object.values(reviews).includes('escalate')) rules.push('plannerEscalation');
  }
  if (plan.phase === 'error') rules.push('serviceRule');
  return rules;
}

export function governanceStatus(turn: Turn | undefined): GovernanceStatus {
  if (turn?.phase !== 'ready') return 'monitoring';
  const rules = escalationRules(turn);
  if (rules.some((rule) => rule !== 'signOff')) return 'escalationTriggered';
  return rules.includes('signOff') ? 'approvalRequired' : 'monitoring';
}

export function ruleDetail(rule: Rule, plan: ReadyTurn['plan'], t: WorkspaceTranslate): string {
  switch (rule) {
    case 'stockoutRule': return t('stockoutRuleDetail');
    case 'policyRule': return t('policyRuleDetail');
    case 'securityRule': return t('securityRuleDetail');
    case 'signOff': return t('signOffRuleDetail');
    case 'serviceRule': return t(plan.phase === 'error' && plan.unavailable ? 'missing' : 'serviceError');
    case 'plannerEscalation': return '';
  }
}

export function escalationBrief(turn: ReadyTurn, t: WorkspaceTranslate, number: Intl.NumberFormat, synthetic: string): string {
  const { evidence, scenario, plan } = turn;
  const metric = (label: string, value: number): string => '- ' + label + ' — ' + number.format(value);
  const citations = [...new Set(evidence.passages.map(({ citation }) => citation))];
  const reviews = plan.phase === 'ready' ? draftLines(plan.answer).flatMap((line, index) => {
    const action = actionText(line);
    return action ? ['- ' + t(reviewLabel(plan.reviews[index])) + ' — ' + action] : [];
  }) : [];
  return [
    '# ' + t('briefingTitle'),
    synthetic,
    '',
    '## ' + t('context'),
    evidence.product.id + ' · ' + evidence.product.name,
    t('snapshot') + ' — ' + evidence.as_of,
    metric(t('arrivalDay'), scenario.delay),
    metric(t('safety'), scenario.safety_stock),
    '',
    '## ' + t('results'),
    metric(t('daysOfCover'), evidence.inventory.days_until_stockout),
    metric(t('stockAtArrival'), evidence.inventory.stock_at_arrival),
    metric(t('unitsShort'), evidence.inventory.shortage_units),
    '',
    '## ' + t('rules'),
    ...escalationRules(turn).map((rule) => {
      const detail = ruleDetail(rule, plan, t);
      return '- ' + t(rule) + (detail ? ' — ' + detail : '');
    }),
    ...(evidence.excluded_passages ? [metric(t('excluded'), evidence.excluded_passages)] : []),
    '',
    '## ' + t('passages'),
    ...(citations.length ? citations.map((citation) => '- [' + citation + ']') : ['- ' + t('policyRule')]),
    '',
    '## ' + t('approvals'),
    ...(reviews.length ? reviews : ['- ' + t('noDraft')]),
    '',
    t('oversightDetail'),
  ].join('\n');
}
