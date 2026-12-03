import time
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import Settings, settings
from app.core.database import create_all_tables, async_session_maker
from app.core.seed import seed_database
from app.api.routes.auth import router as auth_router
from app.api.routes.events import router as events_router
from app.api.routes.registrations import router as registrations_router
from app.api.routes.attendance import router as attendance_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.admin import router as admin_router
from app.api.routes.institutions import router as institutions_router
from app.api.routes.super_admin import router as super_admin_router
from app.api.routes.feed import router as feed_router
from app.api.routes.clubs import router as clubs_router
from app.api.routes.resources import router as resources_router
from app.api.routes.facilities import router as facilities_router
from app.api.routes.helpdesk import router as helpdesk_router
from app.api.routes.lost_found import router as lost_found_router
from app.api.routes.student_network import router as network_router
from app.api.routes.planner import router as planner_router
from app.api.routes.marketplace import router as marketplace_router
from app.api.routes.polls import router as polls_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.search import router as search_router
from app.api.routes.intelligence import router as intelligence_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("campusconnect")

# In-memory Prometheus metrics collectors
metrics_data = {
    "requests_total": 0,
    "requests_by_status": {},
    "requests_by_path": {},
    "errors_total": 0,
    "total_duration_seconds": 0.0,
    "start_time": time.time(),
}

_DEV_DEFAULT_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "*",
]


def resolve_cors_origins(cfg: Settings = settings) -> list[str]:
    """Return allowed CORS origins; never allow wildcard or localhost defaults in production."""
    configured = [o.strip() for o in cfg.CORS_ORIGINS.split(",") if o.strip()]
    if cfg.is_production:
        return [origin for origin in configured if origin != "*"]
    return configured or list(_DEV_DEFAULT_ORIGINS)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Application lifespan: validate runtime configuration, initialize schema, and optionally seed demo data."""
    cfg = settings
    cfg.validate_runtime_security()
    logger.info(
        "Starting CampusConnect 3.0 Multi-Tenant API Server (environment=%s, demo_seed=%s)...",
        cfg.ENVIRONMENT,
        cfg.demo_seed_enabled,
    )
    await create_all_tables()
    if cfg.demo_seed_enabled:
        async with async_session_maker() as db:
            await seed_database(db)
    else:
        logger.info("Demo seeding disabled. Preserving existing database without seeding.")
    yield
    logger.info("Shutting down CampusConnect API Server...")


def create_app(cfg: Settings = settings) -> FastAPI:
    """Build and configure a FastAPI instance for the given settings."""

    @asynccontextmanager
    async def custom_lifespan(_app: FastAPI):
        cfg.validate_runtime_security()
        logger.info(
            "Starting CampusConnect 3.0 Multi-Tenant API Server (environment=%s, demo_seed=%s)...",
            cfg.ENVIRONMENT,
            cfg.demo_seed_enabled,
        )
        await create_all_tables()
        if cfg.demo_seed_enabled:
            async with async_session_maker() as db:
                await seed_database(db)
        else:
            logger.info("Demo seeding disabled. Preserving existing database without seeding.")
        yield
        logger.info("Shutting down CampusConnect API Server...")

    application = FastAPI(
        title="CampusConnect 3.0 Multi-Tenant Campus SaaS API",
        description="Comprehensive Multi-Tenant Campus Operating System & Event Management Platform",
        version="3.0.0",
        lifespan=lifespan if cfg is settings else custom_lifespan,
        docs_url=None if cfg.is_production else "/docs",
        redoc_url=None if cfg.is_production else "/redoc",
        openapi_url=None if cfg.is_production else "/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolve_cors_origins(cfg),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def metrics_middleware(request: Request, call_next):
        """Middleware to track HTTP request metrics, latency, and status codes."""
        start_time = time.time()
        path = request.url.path
        metrics_data["requests_total"] += 1
        metrics_data["requests_by_path"][path] = metrics_data["requests_by_path"].get(path, 0) + 1

        try:
            response = await call_next(request)
            duration = time.time() - start_time
            metrics_data["total_duration_seconds"] += duration
            status_code = response.status_code

            metrics_data["requests_by_status"][status_code] = metrics_data["requests_by_status"].get(status_code, 0) + 1
            if status_code >= 400:
                metrics_data["errors_total"] += 1

            response.headers["X-Response-Time"] = f"{duration:.4f}s"
            return response
        except Exception as exc:
            duration = time.time() - start_time
            metrics_data["total_duration_seconds"] += duration
            metrics_data["errors_total"] += 1
            metrics_data["requests_by_status"][500] = metrics_data["requests_by_status"].get(500, 0) + 1
            raise exc

    # Health, Readiness, and Metrics endpoints
    @application.get("/health", tags=["system"])
    async def health_check():
        """Health check endpoint for liveness probes."""
        return {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": "CampusConnect 3.0 Multi-Tenant API",
            "version": "3.0.0",
            "uptime_seconds": round(time.time() - metrics_data["start_time"], 2),
        }

    @application.get("/ready", tags=["system"])
    async def readiness_check():
        """Readiness check endpoint for service availability and DB connectivity."""
        try:
            async with async_session_maker() as db:
                await db.execute(text("SELECT 1"))
        except Exception:
            logger.exception("Readiness database check failed")
            return Response(
                content='{"status": "not_ready", "database": "unhealthy"}',
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                media_type="application/json",
            )

        return {
            "status": "ready",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "checks": {
                "database": "ok",
                "application": "ok",
            },
        }

    @application.get("/metrics", tags=["system"])
    async def prometheus_metrics():
        """Prometheus-compatible plain text metrics endpoint."""
        uptime = time.time() - metrics_data["start_time"]
        total_reqs = metrics_data["requests_total"]
        avg_latency = metrics_data["total_duration_seconds"] / total_reqs if total_reqs > 0 else 0.0

        lines = [
            "# HELP campusconnect_uptime_seconds Total application uptime in seconds",
            "# TYPE campusconnect_uptime_seconds gauge",
            f"campusconnect_uptime_seconds {uptime:.2f}",
            "# HELP campusconnect_requests_total Total number of HTTP requests processed",
            "# TYPE campusconnect_requests_total counter",
            f"campusconnect_requests_total {total_reqs}",
            "# HELP campusconnect_errors_total Total number of HTTP requests resulting in 4xx/5xx",
            "# TYPE campusconnect_errors_total counter",
            f"campusconnect_errors_total {metrics_data['errors_total']}",
            "# HELP campusconnect_average_latency_seconds Average request response time in seconds",
            "# TYPE campusconnect_average_latency_seconds gauge",
            f"campusconnect_average_latency_seconds {avg_latency:.6f}",
        ]

        for status_code, count in metrics_data["requests_by_status"].items():
            lines.append(f'campusconnect_requests_by_status{{status="{status_code}"}} {count}')

        return Response(content="\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")

    # Include All API Routers (Existing Core + CampusConnect 3.0 Multi-Tenant Modules)
    application.include_router(auth_router)
    application.include_router(events_router)
    application.include_router(registrations_router)
    application.include_router(attendance_router)
    application.include_router(analytics_router)
    application.include_router(admin_router)
    application.include_router(institutions_router)
    application.include_router(super_admin_router)
    application.include_router(feed_router)
    application.include_router(clubs_router)
    application.include_router(resources_router)
    application.include_router(facilities_router)
    application.include_router(helpdesk_router)
    application.include_router(lost_found_router)
    application.include_router(network_router)
    application.include_router(planner_router)
    application.include_router(marketplace_router)
    application.include_router(polls_router)
    application.include_router(notifications_router)
    application.include_router(search_router)
    application.include_router(intelligence_router)

    @application.get("/", tags=["system"])
    async def root():
        return {
            "name": "CampusConnect 3.0 API",
            "description": "Multi-Tenant Campus Operating System & Smart Event Hub",
            "version": "3.0.0",
            "docs_url": None if cfg.is_production else "/docs",
            "health_url": "/health",
            "metrics_url": "/metrics",
        }

    return application


app = create_app(settings)
