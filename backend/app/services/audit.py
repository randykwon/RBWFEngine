from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.models.domain import AuditEvent
from app.models.orm import AuditEventORM
from app.services.mappers import audit_event_from_orm


class AuditLogger:
    def record(
        self,
        db: Session,
        user: CurrentUser,
        action: str,
        resource_type: str,
        resource_id: str,
        before_value: dict[str, Any] | None = None,
        after_value: dict[str, Any] | None = None,
    ) -> AuditEvent:
        row = AuditEventORM(
            tenant_id=user.tenant_id,
            actor_user_id=user.id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            before_value=before_value,
            after_value=after_value,
        )
        db.add(row)
        db.flush()
        event = audit_event_from_orm(row)
        return event


audit_logger = AuditLogger()
