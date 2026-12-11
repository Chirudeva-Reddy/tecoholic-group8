export interface Product { id: string; name: string }
export interface Scenario { product: string; question: string; delay: number; safety_stock: number }
export interface Evidence {
  product: Product;
  as_of: string;
  stock: number;
  daily_demand: number;
  inventory: { days_until_stockout: number; stock_at_arrival: number; shortage_units: number };
  passages: { citation: string; text: string }[];
  suppliers: string[];
  excluded_passages: number;
}

export class RequestError extends Error {
  readonly status: number;

  constructor(status: number) {
    super('Workspace API returned HTTP ' + status);
    this.status = status;
  }
}

export async function requestJson<T>(path: string, options: RequestInit): Promise<T> {
  const response: Response = await fetch(path, options);
  if (!response.ok) throw new RequestError(response.status);
  return await response.json() as T;
}

export function post(body: Scenario | (Scenario & { language: 'en' | 'ar' })): RequestInit {
  return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
}
