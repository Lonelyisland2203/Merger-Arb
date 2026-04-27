import { useEffect, useState } from "react";
import { api, type Deal, type FactorScore, type Prediction } from "../api/client";
import { FactorHeatmap } from "../components/FactorHeatmap";
import { ProbabilityChart } from "../components/ProbabilityChart";

export function DealDetailPage({ dealId }: { dealId: string }) {
  const [deal, setDeal] = useState<Deal | null>(null);
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [scores, setScores] = useState<Record<string, FactorScore[]>>({});

  useEffect(() => {
    api.history(dealId).then((data) => {
      setDeal(data.deal);
      setPredictions(data.predictions);
      setScores(data.factor_scores);
    });
  }, [dealId]);

  if (!deal) return <p>Loading...</p>;

  return (
    <section>
      <div className="detail-head">
        <h1>
          {deal.target_ticker} / {deal.acquirer_ticker ?? "-"}
        </h1>
        <span className="muted">{deal.structure} | announced {deal.announce_date}</span>
      </div>
      <h2>Probability</h2>
      <ProbabilityChart predictions={predictions} />
      <h2>Factors</h2>
      <FactorHeatmap predictions={predictions} scores={scores} />
    </section>
  );
}
