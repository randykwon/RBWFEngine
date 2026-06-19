from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, TypeDecorator

from app.core.database import Base
from app.models.domain import utcnow


class GUID(TypeDecorator):
    impl = String
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return str(value)


class PortableJSON(TypeDecorator):
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(JSON())


class WorkflowORM(Base):
    __tablename__ = "workflows"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    owner_user_id: Mapped[str] = mapped_column(GUID(), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    latest_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    versions: Mapped[List[WorkflowVersionORM]] = relationship(
        back_populates="workflow",
        cascade="all, delete-orphan",
        order_by="WorkflowVersionORM.version",
    )


class TenantORM(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class TeamORM(Base):
    __tablename__ = "teams"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_teams_tenant_name"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class DepartmentORM(Base):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_departments_tenant_name"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    parent_department_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("departments.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserORM(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserTeamORM(Base):
    __tablename__ = "user_teams"
    __table_args__ = (UniqueConstraint("user_id", "team_id", name="uq_user_teams_user_team"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("users.id"), index=True, nullable=False)
    team_id: Mapped[str] = mapped_column(GUID(), ForeignKey("teams.id"), index=True, nullable=False)


class UserDepartmentORM(Base):
    __tablename__ = "user_departments"
    __table_args__ = (UniqueConstraint("user_id", "department_id", name="uq_user_departments_user_department"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    user_id: Mapped[str] = mapped_column(GUID(), ForeignKey("users.id"), index=True, nullable=False)
    department_id: Mapped[str] = mapped_column(GUID(), ForeignKey("departments.id"), index=True, nullable=False)


class PermissionORM(Base):
    __tablename__ = "permissions"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)


class RoleORM(Base):
    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_roles_tenant_name"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RolePermissionORM(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (UniqueConstraint("role_id", "permission_id", name="uq_role_permissions_role_perm"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    role_id: Mapped[str] = mapped_column(GUID(), ForeignKey("roles.id"), index=True, nullable=False)
    permission_id: Mapped[str] = mapped_column(GUID(), ForeignKey("permissions.id"), index=True, nullable=False)


class SubjectRoleORM(Base):
    __tablename__ = "subject_roles"
    __table_args__ = (
        UniqueConstraint("subject_type", "subject_id", "role_id", name="uq_subject_roles_subject_role"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    subject_type: Mapped[str] = mapped_column(String(32), nullable=False)
    subject_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    role_id: Mapped[str] = mapped_column(GUID(), ForeignKey("roles.id"), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ObjectAccessPolicyORM(Base):
    __tablename__ = "object_access_policies"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "object_type",
            "object_key",
            "action",
            "subject_type",
            "subject_id",
            name="uq_object_policy_scope",
        ),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    object_type: Mapped[str] = mapped_column(String(80), nullable=False)
    object_key: Mapped[str] = mapped_column(String(512), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    effect: Mapped[str] = mapped_column(String(16), nullable=False)
    subject_type: Mapped[str] = mapped_column(String(32), nullable=False)
    subject_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PropertyAccessPolicyORM(Base):
    __tablename__ = "property_access_policies"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "object_type",
            "object_key",
            "property_key",
            "subject_type",
            "subject_id",
            name="uq_property_policy_scope",
        ),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    object_type: Mapped[str] = mapped_column(String(80), nullable=False)
    object_key: Mapped[str] = mapped_column(String(512), nullable=False)
    property_key: Mapped[str] = mapped_column(String(160), nullable=False)
    visibility: Mapped[str] = mapped_column(String(32), nullable=False)
    mask_strategy: Mapped[Optional[str]] = mapped_column(String(80))
    subject_type: Mapped[str] = mapped_column(String(32), nullable=False)
    subject_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class KnowledgeAccessPolicyORM(Base):
    __tablename__ = "knowledge_access_policies"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "knowledge_type",
            "knowledge_key",
            "action",
            "subject_type",
            "subject_id",
            name="uq_knowledge_policy_scope",
        ),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    knowledge_type: Mapped[str] = mapped_column(String(80), nullable=False)
    knowledge_key: Mapped[str] = mapped_column(String(512), nullable=False)
    security_grade: Mapped[str] = mapped_column(String(80), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    effect: Mapped[str] = mapped_column(String(16), nullable=False)
    subject_type: Mapped[str] = mapped_column(String(32), nullable=False)
    subject_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AgentDataScopeORM(Base):
    __tablename__ = "agent_data_scopes"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "agent_key",
            "object_type",
            "object_key",
            "action",
            name="uq_agent_data_scope",
        ),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), ForeignKey("tenants.id"), index=True, nullable=False)
    agent_key: Mapped[str] = mapped_column(String(160), nullable=False)
    object_type: Mapped[str] = mapped_column(String(80), nullable=False)
    object_key: Mapped[str] = mapped_column(String(512), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    effect: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class WorkflowVersionORM(Base):
    __tablename__ = "workflow_versions"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    workflow_id: Mapped[str] = mapped_column(GUID(), ForeignKey("workflows.id"), index=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    definition: Mapped[dict] = mapped_column(PortableJSON(), nullable=False)
    dag_id: Mapped[Optional[str]] = mapped_column(String(512))
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    workflow: Mapped[WorkflowORM] = relationship(back_populates="versions")


class WorkflowRunORM(Base):
    __tablename__ = "workflow_runs"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    workflow_id: Mapped[str] = mapped_column(GUID(), ForeignKey("workflows.id"), index=True, nullable=False)
    workflow_version_id: Mapped[str] = mapped_column(GUID(), ForeignKey("workflow_versions.id"), nullable=False)
    airflow_dag_id: Mapped[str] = mapped_column(String(512), nullable=False)
    airflow_dag_run_id: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class AuditEventORM(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    actor_user_id: Mapped[str] = mapped_column(GUID(), nullable=False)
    action: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    before_value: Mapped[Optional[dict]] = mapped_column(PortableJSON())
    after_value: Mapped[Optional[dict]] = mapped_column(PortableJSON())
    request_id: Mapped[Optional[str]] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
