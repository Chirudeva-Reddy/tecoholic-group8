import type { Language } from "../../copy";

export interface Product {
  id: string;
  name: string;
}
export interface ContractFacts {
  bl_number: string;
  incoterm: string;
  free_time_days: number;
  demurrage_aed_per_container_day: number;
  contract_value_aed: number;
  required_delivery: string;
  grace_days: number;
  penalty_rate_per_day: number;
  penalty_cap_rate: number;
  force_majeure_events: string[];
  disruption_cause: string;
}
export interface Facts {
  question: string;
  product: string;
  decision_date: string;
  original_eta: string;
  reported_delay_days: number;
  safety_stock: number;
  hormuz_closed: boolean;
  containers_40ft: number | null;
  cargo_weight_kg: number | null;
  cif_value_aed: number | null;
  clearance: "mainland" | "free_zone" | null;
  contract: ContractFacts | null;
}
export type OptionId =
  "jebel_ali_wait" | "khalifa" | "khor_fakkan" | "fujairah" | "dwc_sea_air";
export interface RouteOption {
  corridor: {
    corridor_id: OptionId;
    available: boolean;
    delivered: string | null;
    extra_cost_aed: number | null;
    shortage_units: number | null;
  };
  contract_exposure: { demurrage_aed: number; penalty_aed: number } | null;
  landed_cost: { total_aed: number } | null;
}
export type MissingInput =
  | "containers_40ft"
  | "cargo_weight_kg"
  | "cif_value_aed"
  | "clearance"
  | "contract";
export type EscalationReason =
  | "inventory_shortage"
  | "no_policy_evidence"
  | "excluded_passages"
  | "contract_penalty"
  | "force_majeure"
  | "destination_charges_payer";
export interface Snapshot {
  id: string;
  facts: Facts;
  product: Product;
  inventory_as_of: string;
  revised_eta: string;
  days_until_revised_eta: number;
  inventory: {
    days_until_stockout: number;
    stock_at_arrival: number;
    shortage_units: number;
  };
  options: RouteOption[];
  passages: { citation: string; text: string }[];
  excluded_passages: number;
  suppliers: string[];
  missing_inputs: MissingInput[];
  escalation_reasons: EscalationReason[];
  assumptions: Record<Language, string>[];
}
export interface Recommendation {
  id: string;
  action: string;
  rationale: string;
  option_id: OptionId | null;
  citations: string[];
}
export type Decision = "approve" | "hold" | "escalate";
export interface DecisionRecord {
  snapshot: Snapshot;
  plan: {
    id: string;
    language: Language;
    summary: string;
    recommendations: Recommendation[];
  } | null;
  reviews: Partial<Record<string, { decision: Decision; reason: string }>>;
}

export class RequestError extends Error {
  readonly status: number;

  constructor(status: number) {
    super("Workspace API returned HTTP " + status);
    this.status = status;
  }
}

async function request(path: string, options: RequestInit): Promise<Response> {
  const response: Response = await fetch(path, options);
  if (!response.ok) throw new RequestError(response.status);
  return response;
}

export async function requestJson<T>(
  path: string,
  options: RequestInit,
): Promise<T> {
  return (await (await request(path, options)).json()) as T;
}

export function sendJson(method: "POST" | "PUT", body: object): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

export async function downloadBrief(
  { snapshot, plan }: DecisionRecord,
  language: Language,
): Promise<void> {
  const query = new URLSearchParams({
    language,
    ...(plan && { plan_id: plan.id }),
  });
  const response = await request(
    "/api/decisions/" + snapshot.id + "/brief.pdf?" + query.toString(),
    {},
  );
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download =
    "masar-decision-" + snapshot.id.slice(0, 8) + "-" + language + ".pdf";
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
