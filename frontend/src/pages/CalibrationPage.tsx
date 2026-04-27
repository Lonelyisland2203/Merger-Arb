import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ReliabilityDiagram } from "../components/ReliabilityDiagram";

export function CalibrationPage() {
  const [rows, setRows] = useState<Record<string, unknown>[]>([]);

  useEffect(() => {
    api.calibration().then(setRows);
  }, []);

  return (
    <section>
      <h1>Calibration</h1>
      <div className="grid">
        {rows.map((row) => {
          const data = JSON.parse(String(row.reliability_data ?? "[]"));
          return (
            <article className="panel" key={String(row.archetype)}>
              <h2>{String(row.archetype)}</h2>
              <p className="metric">N {String(row.n_resolved)} | Brier {Number(row.brier_score).toFixed(3)}</p>
              <ReliabilityDiagram data={data} />
            </article>
          );
        })}
      </div>
    </section>
  );
}
