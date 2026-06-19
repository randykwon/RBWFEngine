from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    name: str = Field(min_length=1, max_length=160)
    status: str = "active"


class UserRead(BaseModel):
    id: UUID
    tenant_id: UUID
    email: str
    name: str
    status: str


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)


class TeamRead(BaseModel):
    id: UUID
    tenant_id: UUID
    name: str


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    parent_department_id: UUID | None = None


class DepartmentRead(BaseModel):
    id: UUID
    tenant_id: UUID
    name: str
    parent_department_id: UUID | None = None


class PermissionRead(BaseModel):
    id: UUID
    key: str
    category: str
    description: str | None = None


class RoleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    permission_keys: list[str] = Field(default_factory=list)


class RoleRead(BaseModel):
    id: UUID
    tenant_id: UUID
    name: str
    description: str | None = None
    permissions: list[str]


class AssignRoleRequest(BaseModel):
    subject_type: str = Field(pattern="^(user|team)$")
    subject_id: UUID
    role_id: UUID


class AssignDepartmentRequest(BaseModel):
    user_id: UUID
    department_id: UUID


class ObjectAccessPolicyCreate(BaseModel):
    object_type: str = Field(min_length=1, max_length=80)
    object_key: str = Field(min_length=1, max_length=512)
    action: str = Field(pattern="^(read|write|execute|admin)$")
    effect: str = Field(pattern="^(allow|deny)$")
    subject_type: str = Field(pattern="^(user|team|department|role)$")
    subject_id: UUID


class ObjectAccessPolicyRead(ObjectAccessPolicyCreate):
    id: UUID
    tenant_id: UUID


class PropertyAccessPolicyCreate(BaseModel):
    object_type: str = Field(min_length=1, max_length=80)
    object_key: str = Field(min_length=1, max_length=512)
    property_key: str = Field(min_length=1, max_length=160)
    visibility: str = Field(pattern="^(visible|masked|hidden)$")
    mask_strategy: str | None = Field(default=None, max_length=80)
    subject_type: str = Field(pattern="^(user|team|department|role)$")
    subject_id: UUID


class PropertyAccessPolicyRead(PropertyAccessPolicyCreate):
    id: UUID
    tenant_id: UUID


class ObjectAccessDecision(BaseModel):
    object_type: str
    object_key: str
    action: str
    allowed: bool
    matched_policy_id: UUID | None = None
    reason: str


class PropertyAccessDecision(BaseModel):
    object_type: str
    object_key: str
    property_key: str
    visibility: str
    mask_strategy: str | None = None
    matched_policy_id: UUID | None = None


class KnowledgeAccessPolicyCreate(BaseModel):
    knowledge_type: str = Field(min_length=1, max_length=80)
    knowledge_key: str = Field(min_length=1, max_length=512)
    security_grade: str = Field(default="internal", min_length=1, max_length=80)
    action: str = Field(pattern="^(read|write|admin)$")
    effect: str = Field(pattern="^(allow|deny)$")
    subject_type: str = Field(pattern="^(user|team|department|role)$")
    subject_id: UUID


class KnowledgeAccessPolicyRead(KnowledgeAccessPolicyCreate):
    id: UUID
    tenant_id: UUID


class AgentDataScopeCreate(BaseModel):
    agent_key: str = Field(min_length=1, max_length=160)
    object_type: str = Field(min_length=1, max_length=80)
    object_key: str = Field(min_length=1, max_length=512)
    action: str = Field(pattern="^(read|write|execute)$")
    effect: str = Field(pattern="^(allow|deny)$")


class AgentDataScopeRead(AgentDataScopeCreate):
    id: UUID
    tenant_id: UUID
