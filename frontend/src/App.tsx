import { Activity, Bell, Gauge, Table2 } from "lucide-react";
import { useEffect, useState } from "react";
import { AlertsPage } from "./pages/AlertsPage";
import { CalibrationPage } from "./pages/CalibrationPage";
import { DealDetailPage } from "./pages/DealDetailPage";
import { DealsPage } from "./pages/DealsPage";

type View = "deals" | "calibration" | "alerts" | "detail";

export function App() {
  const [view, setView] = useState<View>("deals");
  const [dealId, setDealId] = useState<string | null>(null);

  useEffect(() => {
    const onPop = () => {
      const params = new URLSearchParams(location.search);
      const id = params.get("deal");
      if (id) {
        setDealId(id);
        setView("detail");
      }
    };
    onPop();
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const openDeal = (id: string) => {
    history.pushState(null, "", `?deal=${encodeURIComponent(id)}`);
    setDealId(id);
    setView("detail");
  };

  const openView = (next: View) => {
    history.pushState(null, "", "/");
    setView(next);
  };

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <Activity size={20} />
          <span>Deal Monitor</span>
        </div>
        <button className={view === "deals" || view === "detail" ? "nav active" : "nav"} onClick={() => openView("deals")}>
          <Table2 size={18} />
          Deals
        </button>
        <button className={view === "calibration" ? "nav active" : "nav"} onClick={() => openView("calibration")}>
          <Gauge size={18} />
          Calibration
        </button>
        <button className={view === "alerts" ? "nav active" : "nav"} onClick={() => openView("alerts")}>
          <Bell size={18} />
          Alerts
        </button>
      </aside>
      <main className="main">
        {view === "deals" && <DealsPage onOpenDeal={openDeal} />}
        {view === "detail" && dealId && <DealDetailPage dealId={dealId} />}
        {view === "calibration" && <CalibrationPage />}
        {view === "alerts" && <AlertsPage />}
      </main>
    </div>
  );
}
