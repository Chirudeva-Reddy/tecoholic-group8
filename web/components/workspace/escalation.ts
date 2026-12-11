import type { Decision, EscalationReason } from "./api";
import type { WorkspaceTranslate } from "./copy";
import type { DraftState, ReadyTurn, Turn } from "./conversation";

type Rule =
  | "stockoutRule"
  | "contractRule"
  | "policyRule"
  | "securityRule"
  | "signOff"
  | "serviceRule"
  | "plannerEscalation";
export type GovernanceStatus =
  "monitoring" | "approvalRequired" | "escalationTriggered";

export function reviewLabel(
  decision: Decision | undefined,
): "signedOff" | "onHold" | "escalated" | "unreviewed" {
  if (decision === "approve") return "signedOff";
  if (decision === "hold") return "onHold";
  if (decision === "escalate") return "escalated";
  return "unreviewed";
}

export function escalationRules({ record, draft }: ReadyTurn): Rule[] {
  const { snapshot, plan, reviews } = record;
  const has = (...reasons: EscalationReason[]): boolean =>
    reasons.some((reason) => snapshot.escalation_reasons.includes(reason));
  const rules: Rule[] = [];
  if (has("inventory_shortage")) rules.push("stockoutRule");
  if (has("contract_penalty", "force_majeure", "destination_charges_payer"))
    rules.push("contractRule");
  if (has("no_policy_evidence")) rules.push("policyRule");
  if (has("excluded_passages")) rules.push("securityRule");
  if (plan) {
    const current = plan.recommendations.map(({ id }) => reviews[id]?.decision);
    if (current.some((decision) => decision !== "approve"))
      rules.push("signOff");
    if (current.includes("escalate")) rules.push("plannerEscalation");
  }
  if (draft === "error" || draft === "unavailable") rules.push("serviceRule");
  return rules;
}

export function governanceStatus(turn: Turn | undefined): GovernanceStatus {
  if (turn?.phase !== "ready") return "monitoring";
  const rules = escalationRules(turn);
  if (rules.some((rule) => rule !== "signOff")) return "escalationTriggered";
  return rules.includes("signOff") ? "approvalRequired" : "monitoring";
}

export function ruleDetail(
  rule: Rule,
  draft: DraftState,
  t: WorkspaceTranslate,
): string {
  switch (rule) {
    case "stockoutRule":
      return t("stockoutRuleDetail");
    case "contractRule":
      return t("contractRuleDetail");
    case "policyRule":
      return t("policyRuleDetail");
    case "securityRule":
      return t("securityRuleDetail");
    case "signOff":
      return t("signOffRuleDetail");
    case "serviceRule":
      return t(draft === "unavailable" ? "missing" : "serviceError");
    case "plannerEscalation":
      return "";
  }
}

export function escalationBrief(
  turn: ReadyTurn,
  t: WorkspaceTranslate,
  number: Intl.NumberFormat,
  synthetic: string,
): string {
  const { snapshot, plan, reviews } = turn.record;
  const metric = (label: string, value: number): string =>
    "- " + label + " — " + number.format(value);
  const citations = [
    ...new Set(snapshot.passages.map(({ citation }) => citation)),
  ];
  const reviewed =
    plan?.recommendations.map(({ id, action }) => {
      const review = reviews[id];
      return (
        "- " +
        t(reviewLabel(review?.decision)) +
        " — " +
        action +
        (review?.reason ? " (" + review.reason + ")" : "")
      );
    }) ?? [];
  return [
    "# " + t("briefingTitle"),
    synthetic,
    "",
    "## " + t("context"),
    snapshot.product.id + " · " + snapshot.product.name,
    t("snapshot") + " — " + snapshot.inventory_as_of,
    t("revisedEta") + " — " + snapshot.revised_eta,
    metric(t("arrivalDay"), snapshot.days_until_revised_eta),
    metric(t("safety"), snapshot.facts.safety_stock),
    "",
    "## " + t("results"),
    metric(t("daysOfCover"), snapshot.inventory.days_until_stockout),
    metric(t("stockAtArrival"), snapshot.inventory.stock_at_arrival),
    metric(t("unitsShort"), snapshot.inventory.shortage_units),
    "",
    "## " + t("rules"),
    ...escalationRules(turn).map((rule) => {
      const detail = ruleDetail(rule, turn.draft, t);
      return "- " + t(rule) + (detail ? " — " + detail : "");
    }),
    ...(snapshot.excluded_passages
      ? [metric(t("excluded"), snapshot.excluded_passages)]
      : []),
    "",
    "## " + t("passages"),
    ...(citations.length
      ? citations.map((citation) => "- [" + citation + "]")
      : ["- " + t("policyRule")]),
    "",
    "## " + t("approvals"),
    ...(reviewed.length ? reviewed : ["- " + t("noDraft")]),
    "",
    t("oversightDetail"),
  ].join("\n");
}
