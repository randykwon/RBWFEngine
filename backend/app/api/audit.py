from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_permission
from app.models.domain import AuditEvent
from app.models.orm import AuditEventORM
from app.services.mappers import audit_event_from_orm

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=list[AuditEvent])
async def list_audit_logs(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AuditEvent]:
    require_permission(user, "audit.view")
    statement = (
        select(AuditEventORM)
        .where(AuditEventORM.tenant_id == user.tenant_id)
        .order_by(desc(AuditEventORM.created_at))
    )
    return [audit_event_from_orm(row) for row in db.scalars(statement)]
