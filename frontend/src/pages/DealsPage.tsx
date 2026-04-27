import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type DealRow } from "../api/client";
import { DealTable } from "../components/DealTable";

export function DealsPage({ onOpenDeal }: { onOpenDeal: (dealId: string) => void }) {
  const [rows, setRows] = useState<DealRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = () => api.deals().then(setRows).catch((err) => setError(String(err)));

  useEffect(() => {
    void load();
  }, []);

  return (
    <section>
      <div className="toolbar">
        <h1>Active Deals</h1>
        <button className="icon-button" title="Refresh" onClick={load}>
          <RefreshCw size={18} />
        </button>
      </div>
      {error && <p className="error">{error}</p>}
      <DealTable rows={rows} onOpenDeal={onOpenDeal} />
    </section>
  );
}
