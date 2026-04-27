import { useEffect, useState } from "react";
import { api } from "../api/client";

export function AlertsPage() {
  const [alerts, setAlerts] = useState<Record<string, unknown>[]>([]);

  useEffect(() => {
    api.alerts().then(setAlerts);
  }, []);

  return (
    <section>
      <h1>Alerts</h1>
      <div className="alert-list">
        {alerts.map((alert) => (
          <article className={`alert ${String(alert.severity)}`} key={String(alert.alert_id)}>
            <strong>{String(alert.alert_type)}</strong>
            <span>{String(alert.deal_id)}</span>
            <pre>{String(alert.payload)}</pre>
          </article>
        ))}
      </div>
    </section>
  );
}
