import type { ContractFacts, Facts } from "./api";
import type { WorkspaceTranslate } from "./copy";

export const exampleProduct = "PRD-011";

const empty = {
  product: "",
  decisionDate: "",
  originalEta: "",
  delay: "",
  safety: "",
  strait: "",
  containers: "",
  weight: "",
  cif: "",
  clearance: "",
  blNumber: "",
  incoterm: "",
  freeTime: "",
  demurrage: "",
  contractValue: "",
  requiredDelivery: "",
  graceDays: "",
  penaltyRate: "",
  penaltyCap: "",
  cause: "",
  forceMajeure: "",
};
export type Parameters = typeof empty;
export const emptyParameters: Parameters = empty;
/** Synthetic example. Every value is fictional. */
export const exampleParameters: Parameters = {
  product: exampleProduct,
  decisionDate: "2026-11-30",
  originalEta: "2026-12-02",
  delay: "7",
  safety: "0",
  strait: "open",
  containers: "2",
  weight: "8000",
  cif: "85000",
  clearance: "mainland",
  blNumber: "SYNTHETIC-BL-001",
  incoterm: "CIF",
  freeTime: "3",
  demurrage: "450",
  contractValue: "120000",
  requiredDelivery: "2026-12-07",
  graceDays: "1",
  penaltyRate: "1",
  penaltyCap: "10",
  cause: "port congestion",
  forceMajeure: "",
};

export const contractKeys = [
  "blNumber",
  "incoterm",
  "freeTime",
  "demurrage",
  "contractValue",
  "requiredDelivery",
  "graceDays",
  "penaltyRate",
  "penaltyCap",
  "cause",
] as const;

export interface NumberRule {
  max: number;
  min?: number;
  whole?: boolean;
}
export const numberRules = {
  delay: { max: 365, whole: true },
  safety: { max: 1_000_000 },
  containers: { min: 1, max: 10_000, whole: true },
  weight: { max: 10_000_000 },
  cif: { max: 1_000_000_000 },
  freeTime: { max: 365, whole: true },
  demurrage: { max: 1_000_000 },
  contractValue: { max: 1_000_000_000 },
  graceDays: { max: 365, whole: true },
  penaltyRate: { max: 100 },
  penaltyCap: { max: 100 },
} satisfies Partial<Record<keyof Parameters, NumberRule>>;
export type NumberKey = keyof typeof numberRules;

function isNumberKey(key: keyof Parameters): key is NumberKey {
  return key in numberRules;
}

function valid(key: keyof Parameters, value: string): boolean {
  if (value.trim() === "") return false;
  if (!isNumberKey(key)) return true;
  const rule: NumberRule = numberRules[key];
  const parsed = Number(value);
  return (
    Number.isFinite(parsed) &&
    parsed >= (rule.min ?? 0) &&
    parsed <= rule.max &&
    (!rule.whole || Number.isInteger(parsed))
  );
}

/** A contract is all or nothing, because penalties need every term. */
export function hasContract(parameters: Parameters): boolean {
  return [...contractKeys, "forceMajeure" as const].some(
    (key) => parameters[key].trim() !== "",
  );
}

export function revisedEtaPassed({
  decisionDate,
  originalEta,
  delay,
}: Parameters): boolean {
  const days =
    (Date.parse(originalEta) - Date.parse(decisionDate)) / 86_400_000 +
    Number(delay);
  return days < 0;
}

/** Labels of facts the planner still has to supply or correct. */
export function incompleteLabels(
  parameters: Parameters,
  t: WorkspaceTranslate,
): string[] {
  const required = [
    "product",
    "decisionDate",
    "originalEta",
    "delay",
    "safety",
    "strait",
  ] as const;
  const optional = ["containers", "weight", "cif"] as const;
  const keys = [
    ...required.filter((key) => !valid(key, parameters[key])),
    ...optional.filter(
      (key) => parameters[key].trim() !== "" && !valid(key, parameters[key]),
    ),
    ...(hasContract(parameters)
      ? contractKeys.filter((key) => !valid(key, parameters[key]))
      : []),
  ];
  const labels = keys.map((key) => t(key));
  if (revisedEtaPassed(parameters)) labels.push(t("revisedEtaPassed"));
  return labels;
}

export function toFacts(parameters: Parameters, question: string): Facts {
  const optional = (value: string): number | null =>
    value.trim() === "" ? null : Number(value);
  // Percentages go through toFixed so 7% is sent as 0.07, not 0.07000000000000001.
  const rate = (value: string): number =>
    Number((Number(value) / 100).toFixed(6));
  const contract: ContractFacts | null = hasContract(parameters)
    ? {
        bl_number: parameters.blNumber,
        incoterm: parameters.incoterm,
        free_time_days: Number(parameters.freeTime),
        demurrage_aed_per_container_day: Number(parameters.demurrage),
        contract_value_aed: Number(parameters.contractValue),
        required_delivery: parameters.requiredDelivery,
        grace_days: Number(parameters.graceDays),
        penalty_rate_per_day: rate(parameters.penaltyRate),
        penalty_cap_rate: rate(parameters.penaltyCap),
        force_majeure_events: parameters.forceMajeure
          .split(/[,،]/u)
          .map((event) => event.trim())
          .filter(Boolean),
        disruption_cause: parameters.cause,
      }
    : null;
  return {
    question,
    product: parameters.product,
    decision_date: parameters.decisionDate,
    original_eta: parameters.originalEta,
    reported_delay_days: Number(parameters.delay),
    safety_stock: Number(parameters.safety),
    hormuz_closed: parameters.strait === "closed",
    containers_40ft: optional(parameters.containers),
    cargo_weight_kg: optional(parameters.weight),
    cif_value_aed: optional(parameters.cif),
    clearance:
      parameters.clearance === "mainland" ||
      parameters.clearance === "free_zone"
        ? parameters.clearance
        : null,
    contract,
  };
}
