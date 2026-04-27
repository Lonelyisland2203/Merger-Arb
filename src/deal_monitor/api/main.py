from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from deal_monitor.api.routes import alerts, calibration, deals, history
from deal_monitor.orchestration.scheduler import build_scheduler
from deal_monitor.state.store import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    scheduler = build_scheduler()
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown()


app = FastAPI(title="Deal Monitor", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(deals.router, prefix="/api/deals", tags=["deals"])
app.include_router(history.router, prefix="/api/history", tags=["history"])
app.include_router(calibration.router, prefix="/api/calibration", tags=["calibration"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["alerts"])


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
