from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select, text

from app.core.database import SessionLocal
from app.core.config import get_settings
from app.models.orm import AuditEventORM, WorkflowORM, WorkflowRunORM

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> dict[str, object]:
    try:
        with SessionLocal() as db:
            db.execute(text("select 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "database": "unhealthy"},
        ) from exc
    return {"status": "ready", "checks": {"database": "healthy"}}


@router.get("/version")
async def version() -> dict[str, str]:
    settings = get_settings()
    return {"name": settings.app_name, "environment": settings.environment, "version": "0.1.0"}


@router.get("/metrics")
async def metrics() -> dict[str, object]:
    with SessionLocal() as db:
        workflow_count = db.scalar(select(func.count()).select_from(WorkflowORM)) or 0
        run_count = db.scalar(select(func.count()).select_from(WorkflowRunORM)) or 0
        audit_event_count = db.scalar(select(func.count()).select_from(AuditEventORM)) or 0
    return {
        "service": "rbwfengine-api",
        "metrics": {
            "workflow_count": workflow_count,
            "workflow_run_count": run_count,
            "audit_event_count": audit_event_count,
        },
    }
