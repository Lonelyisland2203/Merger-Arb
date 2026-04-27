import type { FactorScore, Prediction } from "../api/client";

const factors = [
  "reg_primary",
  "reg_secondary",
  "hostility",
  "shareholder",
  "financing",
  "litigation",
  "mac",
  "timeline",
  "strategic",
  "options",
  "arb_positioning",
  "macro"
];

function color(score: number) {
  if (score > 0.5) return "#d9ead3";
  if (score < -0.5) return "#f4cccc";
  return "#f1f5f8";
}

export function FactorHeatmap({
  predictions,
  scores
}: {
  predictions: Prediction[];
  scores: Record<string, FactorScore[]>;
}) {
  const runs = [...predictions].reverse();
  return (
    <div className="heatmap">
      <div className="heatmap-row header">
        <span>Factor</span>
        {runs.map((run) => (
          <span key={run.run_id}>{new Date(run.run_ts).toLocaleDateString()}</span>
        ))}
      </div>
      {factors.map((factor) => (
        <div className="heatmap-row" key={factor}>
          <span>{factor}</span>
          {runs.map((run) => {
            const value = scores[run.run_id]?.find((item) => item.factor_name === factor)?.score ?? 0;
            return (
              <span className="heat-cell" style={{ background: color(value) }} key={run.run_id}>
                {value.toFixed(1)}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
}
