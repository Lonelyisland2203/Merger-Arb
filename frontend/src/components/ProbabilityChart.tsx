import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Prediction } from "../api/client";

export function ProbabilityChart({ predictions }: { predictions: Prediction[] }) {
  const data = [...predictions].reverse().map((p) => ({
    ts: new Date(p.run_ts).toLocaleDateString(),
    market: p.p_market == null ? null : p.p_market * 100,
    options: p.p_options == null ? null : p.p_options * 100,
    factor: p.p_factor == null ? null : p.p_factor * 100
  }));

  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data}>
          <XAxis dataKey="ts" />
          <YAxis domain={[0, 100]} />
          <Tooltip />
          <Line type="monotone" dataKey="market" stroke="#315a7d" strokeWidth={2} dot={false} />
          <Line type="monotone" dataKey="options" stroke="#8b6f22" strokeWidth={2} dot={false} />
          <Line type="monotone" dataKey="factor" stroke="#177245" strokeWidth={2} dot />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
