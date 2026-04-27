import { ArrowUpDown } from "lucide-react";
import type { DealRow } from "../api/client";

const pct = (value: number | null | undefined, decimals = 1) =>
  value == null ? "N/A" : `${(value * 100).toFixed(decimals)}%`;
const pp = (value: number | null | undefined) =>
  value == null ? "N/A" : `${value >= 0 ? "+" : ""}${value.toFixed(1)}pp`;

export function DealTable({ rows, onOpenDeal }: { rows: DealRow[]; onOpenDeal: (dealId: string) => void }) {
  return (
    <table className="data-table">
      <thead>
        <tr>
          {["Ticker", "Archetype", "IRR", "P factor", "Edge", "Conf", "Action"].map((label) => (
            <th key={label}>
              <span className="th-label">
                {label}
                <ArrowUpDown size={14} />
              </span>
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map(({ deal, latest_prediction }) => (
          <tr key={deal.deal_id} onClick={() => onOpenDeal(deal.deal_id)}>
            <td>
              <strong>{deal.target_ticker}</strong>
              <span className="muted"> / {deal.acquirer_ticker ?? "-"}</span>
            </td>
            <td>{latest_prediction?.archetype ?? deal.archetype}</td>
            <td>{pct(latest_prediction?.annualized_irr)}</td>
            <td>{pct(latest_prediction?.p_factor, 0)}</td>
            <td>{pp(latest_prediction?.edge_pp)}</td>
            <td>{latest_prediction?.confidence ?? "N/A"}</td>
            <td>
              <span className={`badge ${latest_prediction?.recommendation ?? "pass"}`}>
                {latest_prediction?.recommendation ?? "pass"}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
