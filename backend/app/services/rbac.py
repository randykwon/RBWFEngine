from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core.security import DEMO_TENANT_ID
from app.models.orm import (
    PermissionORM,
    RoleORM,
    RolePermissionORM,
    SubjectRoleORM,
    TeamORM,
    TenantORM,
    UserORM,
    UserTeamORM,
)
from app.schemas.admin import RoleCreate, TeamCreate, UserCreate


PHASE_1_PERMISSIONS = [
    "workflow.create",
    "workflow.view",
    "workflow.edit",
    "workflow.delete",
    "workflow.run",
    "workflow.monitor",
    "workflow.view_logs",
    "admin.user.manage",
    "admin.role.manage",
    "admin.team.manage",
    "audit.view",
]

DEFAULT_ROLES = {
    "viewer": {"workflow.view", "workflow.monitor", "workflow.view_logs"},
    "operator": {"workflow.view", "workflow.monitor", "workflow.view_logs", "workflow.run"},
    "admin": set(PHASE_1_PERMISSIONS),
}


class RbacService:
    def ensure_seed_data(self, db: Session) -> None:
        tenant = db.get(TenantORM, DEMO_TENANT_ID)
        if tenant is None:
            db.add(TenantORM(id=DEMO_TENANT_ID, name="Demo Tenant"))

        permissions_by_key: dict[str, PermissionORM] = {}
        for key in PHASE_1_PERMISSIONS:
            permission = db.scalar(select(PermissionORM).where(PermissionORM.key == key))
            if permission is None:
                permission = PermissionORM(
                    key=key,
                    category=key.split(".")[0],
                    description=f"Allows {key}",
                )
                db.add(permission)
                db.flush()
            permissions_by_key[key] = permission

        for role_name, permission_keys in DEFAULT_ROLES.items():
            role = self.get_role_by_name(db, DEMO_TENANT_ID, role_name)
            if role is None:
                role = RoleORM(
                    tenant_id=DEMO_TENANT_ID,
                    name=role_name,
                    description=f"Default {role_name} role",
                )
                db.add(role)
                db.flush()

            for key in permission_keys:
                permission = permissions_by_key[key]
                self.ensure_role_permission(db, UUID(str(role.id)), UUID(str(permission.id)))

            user = self.get_user_by_email(db, DEMO_TENANT_ID, f"{role_name}@rbwf.local")
            if user is None:
                user = UserORM(
                    tenant_id=DEMO_TENANT_ID,
                    email=f"{role_name}@rbwf.local",
                    name=f"Demo {role_name.title()}",
                )
                db.add(user)
                db.flush()
            self.assign_role(db, DEMO_TENANT_ID, "user", UUID(str(user.id)), UUID(str(role.id)))

        db.commit()

    def list_users(self, db: Session, tenant_id: UUID) -> list[UserORM]:
        return list(db.scalars(select(UserORM).where(UserORM.tenant_id == tenant_id).order_by(UserORM.email)))

    def create_user(self, db: Session, tenant_id: UUID, payload: UserCreate) -> UserORM:
        if self.get_user_by_email(db, tenant_id, payload.email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")
        user = UserORM(
            tenant_id=tenant_id,
            email=payload.email,
            name=payload.name,
            status=payload.status,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def list_teams(self, db: Session, tenant_id: UUID) -> list[TeamORM]:
        return list(db.scalars(select(TeamORM).where(TeamORM.tenant_id == tenant_id).order_by(TeamORM.name)))

    def create_team(self, db: Session, tenant_id: UUID, payload: TeamCreate) -> TeamORM:
        if db.scalar(select(TeamORM).where(TeamORM.tenant_id == tenant_id, TeamORM.name == payload.name)):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Team already exists")
        team = TeamORM(tenant_id=tenant_id, name=payload.name)
        db.add(team)
        db.commit()
        db.refresh(team)
        return team

    def list_permissions(self, db: Session) -> list[PermissionORM]:
        return list(db.scalars(select(PermissionORM).order_by(PermissionORM.key)))

    def list_roles(self, db: Session, tenant_id: UUID) -> list[RoleORM]:
        return list(db.scalars(select(RoleORM).where(RoleORM.tenant_id == tenant_id).order_by(RoleORM.name)))

    def create_role(self, db: Session, tenant_id: UUID, payload: RoleCreate) -> RoleORM:
        if self.get_role_by_name(db, tenant_id, payload.name):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role already exists")
        role = RoleORM(tenant_id=tenant_id, name=payload.name, description=payload.description)
        db.add(role)
        db.flush()
        for permission_key in payload.permission_keys:
            permission = self.get_permission_by_key(db, permission_key)
            if permission is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Unknown permission: {permission_key}",
                )
            self.ensure_role_permission(db, UUID(str(role.id)), UUID(str(permission.id)))
        db.commit()
        db.refresh(role)
        return role

    def assign_role(
        self,
        db: Session,
        tenant_id: UUID,
        subject_type: str,
        subject_id: UUID,
        role_id: UUID,
    ) -> SubjectRoleORM:
        role = db.get(RoleORM, role_id)
        if role is None or str(role.tenant_id) != str(tenant_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
        self.ensure_subject_exists(db, tenant_id, subject_type, subject_id)
        existing = db.scalar(
            select(SubjectRoleORM).where(
                SubjectRoleORM.subject_type == subject_type,
                SubjectRoleORM.subject_id == subject_id,
                SubjectRoleORM.role_id == role_id,
            )
        )
        if existing is not None:
            return existing
        subject_role = SubjectRoleORM(
            tenant_id=tenant_id,
            subject_type=subject_type,
            subject_id=subject_id,
            role_id=role_id,
        )
        db.add(subject_role)
        db.flush()
        return subject_role

    def commit_role_assignment(
        self,
        db: Session,
        tenant_id: UUID,
        subject_type: str,
        subject_id: UUID,
        role_id: UUID,
    ) -> SubjectRoleORM:
        subject_role = self.assign_role(db, tenant_id, subject_type, subject_id, role_id)
        db.commit()
        db.refresh(subject_role)
        return subject_role

    def permissions_for_user(self, db: Session, tenant_id: UUID, user_id: UUID) -> set[str]:
        direct_permissions = self._permissions_for_subject(db, tenant_id, "user", user_id)
        team_ids = db.scalars(select(UserTeamORM.team_id).where(UserTeamORM.user_id == user_id))
        team_permissions: set[str] = set()
        for team_id in team_ids:
            team_permissions |= self._permissions_for_subject(db, tenant_id, "team", UUID(str(team_id)))
        return direct_permissions | team_permissions

    def role_permission_keys(self, db: Session, role_id: UUID) -> list[str]:
        statement = (
            select(PermissionORM.key)
            .join(RolePermissionORM, RolePermissionORM.permission_id == PermissionORM.id)
            .where(RolePermissionORM.role_id == role_id)
            .order_by(PermissionORM.key)
        )
        return list(db.scalars(statement))

    def get_user_by_email(self, db: Session, tenant_id: UUID, email: str) -> UserORM | None:
        return db.scalar(select(UserORM).where(UserORM.tenant_id == tenant_id, UserORM.email == email))

    def get_role_by_name(self, db: Session, tenant_id: UUID, name: str) -> RoleORM | None:
        return db.scalar(select(RoleORM).where(RoleORM.tenant_id == tenant_id, RoleORM.name == name))

    def get_permission_by_key(self, db: Session, key: str) -> PermissionORM | None:
        return db.scalar(select(PermissionORM).where(PermissionORM.key == key))

    def ensure_role_permission(self, db: Session, role_id: UUID, permission_id: UUID) -> None:
        existing = db.scalar(
            select(RolePermissionORM).where(
                RolePermissionORM.role_id == role_id,
                RolePermissionORM.permission_id == permission_id,
            )
        )
        if existing is None:
            db.add(RolePermissionORM(role_id=role_id, permission_id=permission_id))
            db.flush()

    def ensure_subject_exists(
        self,
        db: Session,
        tenant_id: UUID,
        subject_type: str,
        subject_id: UUID,
    ) -> None:
        if subject_type == "user":
            subject = db.get(UserORM, subject_id)
        elif subject_type == "team":
            subject = db.get(TeamORM, subject_id)
        else:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid subject type")
        if subject is None or str(subject.tenant_id) != str(tenant_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")

    def _permissions_for_subject(
        self,
        db: Session,
        tenant_id: UUID,
        subject_type: str,
        subject_id: UUID,
    ) -> set[str]:
        statement: Select[tuple[str]] = (
            select(PermissionORM.key)
            .join(RolePermissionORM, RolePermissionORM.permission_id == PermissionORM.id)
            .join(RoleORM, RoleORM.id == RolePermissionORM.role_id)
            .join(SubjectRoleORM, SubjectRoleORM.role_id == RoleORM.id)
            .where(
                SubjectRoleORM.tenant_id == tenant_id,
                SubjectRoleORM.subject_type == subject_type,
                SubjectRoleORM.subject_id == subject_id,
            )
        )
        return set(db.scalars(statement))


rbac_service = RbacService()
