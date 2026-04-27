export type Deal = {
  deal_id: string;
  target_ticker: string;
  acquirer_ticker: string | null;
  target_name: string | null;
  acquirer_name: string | null;
  archetype: string;
  structure: "cash" | "stock" | "mixed";
  announce_date: string;
  expected_close: string | null;
  unaffected_price: number;
  status: string;
};

export type Prediction = {
  run_id: string;
  deal_id: string;
  run_ts: string;
  annualized_irr: number | null;
  p_market: number | null;
  p_options: number | null;
  p_factor: number | null;
  edge_pp: number | null;
  confidence: "tight" | "medium" | "wide" | null;
  recommendation: "long" | "short" | "pass" | null;
  archetype: string | null;
};

export type FactorScore = {
  run_id: string;
  deal_id: string;
  factor_name: string;
  score: number;
  weight_cap: number;
  evidence_source: string | null;
  evidence_date: string | null;
  evidence_summary: string | null;
};

export type DealRow = { deal: Deal; latest_prediction: Prediction | null };

async function request<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  return response.json() as Promise<T>;
}

export const api = {
  deals: () => request<DealRow[]>("/api/deals"),
  deal: (dealId: string) => request<DealRow>(`/api/deals/${dealId}`),
  history: (dealId: string) =>
    request<{ deal: Deal; predictions: Prediction[]; factor_scores: Record<string, FactorScore[]> }>(
      `/api/history/${dealId}`
    ),
  calibration: () => request<Record<string, unknown>[]>("/api/calibration"),
  alerts: () => request<Record<string, unknown>[]>("/api/alerts")
};
