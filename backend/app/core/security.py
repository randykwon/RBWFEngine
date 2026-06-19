from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    tenant_id: UUID
    email: str
    permissions: frozenset[str]


DEMO_TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
DEMO_USER_ID = UUID("00000000-0000-0000-0000-000000000101")


async def get_current_user(
    x_demo_role: str | None = Header(default="admin"),
    x_user_email: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> CurrentUser:
    from app.services.rbac import rbac_service

    settings = get_settings()
    if not settings.enable_demo_auth:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Demo header authentication is disabled",
        )

    rbac_service.ensure_seed_data(db)

    email = x_user_email or f"{x_demo_role}@rbwf.local"
    user = rbac_service.get_user_by_email(db, DEMO_TENANT_ID, email)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown user")

    return CurrentUser(
        id=UUID(str(user.id)),
        tenant_id=DEMO_TENANT_ID,
        email=user.email,
        permissions=frozenset(rbac_service.permissions_for_user(db, DEMO_TENANT_ID, UUID(str(user.id)))),
    )


def require_permission(user: CurrentUser, permission: str) -> None:
    if permission not in user.permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing permission: {permission}",
        )
