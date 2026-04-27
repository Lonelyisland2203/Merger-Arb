import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function ReliabilityDiagram({ data }: { data: Array<Record<string, number | null>> }) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data}>
        <XAxis dataKey="bucket" />
        <YAxis domain={[0, 1]} />
        <Tooltip />
        <Bar dataKey="predicted" fill="#315a7d" />
        <Bar dataKey="actual" fill="#177245" />
      </BarChart>
    </ResponsiveContainer>
  );
}
