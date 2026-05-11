from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routers.auth import router as auth_router
from .routers.dashboard import router as dashboard_router
from .routers.events import router as events_router
from .routers.holdings import router as holdings_router
from .routers.market_admin import router as market_admin_router
from .routers.notifications import router as notifications_router
from .routers.portfolios import router as portfolios_router
from .routers.reports import router as reports_router
from .routers.admin_crud import router as admin_crud_router
from .routers.crypto import router as crypto_router
from .routers.scheduler_admin import router as scheduler_admin_router
from .routers.settings import router as settings_router
from .routers.snapshots import router as snapshots_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    from .services.scheduler_service import start_scheduler, shutdown_scheduler
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(
    title="ProAna ——个人投资者的智能资产管家 API",
    description="组合管理、登录鉴权、实时行情接入与 AI 日报生成服务。",
    version="0.2.0",
    root_path="/proana",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(events_router)
app.include_router(portfolios_router)
app.include_router(holdings_router)
app.include_router(market_admin_router)
app.include_router(reports_router)
app.include_router(notifications_router)
app.include_router(scheduler_admin_router)
app.include_router(admin_crud_router)
app.include_router(settings_router)
app.include_router(snapshots_router)
app.include_router(crypto_router)


@app.get("/api/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
