from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_permission
from app.schemas.admin import (
    AssignDepartmentRequest,
    AssignRoleRequest,
    AgentDataScopeCreate,
    AgentDataScopeRead,
    DepartmentCreate,
    DepartmentRead,
    KnowledgeAccessPolicyCreate,
    KnowledgeAccessPolicyRead,
    ObjectAccessDecision,
    ObjectAccessPolicyCreate,
    ObjectAccessPolicyRead,
    PermissionRead,
    PropertyAccessDecision,
    PropertyAccessPolicyCreate,
    PropertyAccessPolicyRead,
    RoleCreate,
    RoleRead,
    TeamCreate,
    TeamRead,
    UserCreate,
    UserRead,
)
from app.services.policies import policy_service
from app.services.rbac import rbac_service

router = APIRouter(prefix="/admin", tags=["admin"])


def _user_read(row) -> UserRead:
    return UserRead(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        email=row.email,
        name=row.name,
        status=row.status,
    )


def _team_read(row) -> TeamRead:
    return TeamRead(id=UUID(str(row.id)), tenant_id=UUID(str(row.tenant_id)), name=row.name)


def _department_read(row) -> DepartmentRead:
    return DepartmentRead(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        name=row.name,
        parent_department_id=UUID(str(row.parent_department_id)) if row.parent_department_id else None,
    )


def _permission_read(row) -> PermissionRead:
    return PermissionRead(
        id=UUID(str(row.id)),
        key=row.key,
        category=row.category,
        description=row.description,
    )


def _role_read(db: Session, row) -> RoleRead:
    role_id = UUID(str(row.id))
    return RoleRead(
        id=role_id,
        tenant_id=UUID(str(row.tenant_id)),
        name=row.name,
        description=row.description,
        permissions=rbac_service.role_permission_keys(db, role_id),
    )


def _object_policy_read(row) -> ObjectAccessPolicyRead:
    return ObjectAccessPolicyRead(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        object_type=row.object_type,
        object_key=row.object_key,
        action=row.action,
        effect=row.effect,
        subject_type=row.subject_type,
        subject_id=UUID(str(row.subject_id)),
    )


def _property_policy_read(row) -> PropertyAccessPolicyRead:
    return PropertyAccessPolicyRead(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        object_type=row.object_type,
        object_key=row.object_key,
        property_key=row.property_key,
        visibility=row.visibility,
        mask_strategy=row.mask_strategy,
        subject_type=row.subject_type,
        subject_id=UUID(str(row.subject_id)),
    )


def _knowledge_policy_read(row) -> KnowledgeAccessPolicyRead:
    return KnowledgeAccessPolicyRead(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        knowledge_type=row.knowledge_type,
        knowledge_key=row.knowledge_key,
        security_grade=row.security_grade,
        action=row.action,
        effect=row.effect,
        subject_type=row.subject_type,
        subject_id=UUID(str(row.subject_id)),
    )


def _agent_scope_read(row) -> AgentDataScopeRead:
    return AgentDataScopeRead(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        agent_key=row.agent_key,
        object_type=row.object_type,
        object_key=row.object_key,
        action=row.action,
        effect=row.effect,
    )


@router.get("/permissions", response_model=list[PermissionRead])
async def list_permissions(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PermissionRead]:
    require_permission(user, "admin.role.manage")
    return [_permission_read(row) for row in rbac_service.list_permissions(db)]


@router.get("/users", response_model=list[UserRead])
async def list_users(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UserRead]:
    require_permission(user, "admin.user.manage")
    return [_user_read(row) for row in rbac_service.list_users(db, user.tenant_id)]


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserRead:
    require_permission(user, "admin.user.manage")
    return _user_read(rbac_service.create_user(db, user.tenant_id, payload))


@router.get("/teams", response_model=list[TeamRead])
async def list_teams(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TeamRead]:
    require_permission(user, "admin.team.manage")
    return [_team_read(row) for row in rbac_service.list_teams(db, user.tenant_id)]


@router.post("/teams", response_model=TeamRead, status_code=status.HTTP_201_CREATED)
async def create_team(
    payload: TeamCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamRead:
    require_permission(user, "admin.team.manage")
    return _team_read(rbac_service.create_team(db, user.tenant_id, payload))


@router.get("/departments", response_model=list[DepartmentRead])
async def list_departments(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DepartmentRead]:
    require_permission(user, "admin.team.manage")
    return [_department_read(row) for row in policy_service.list_departments(db, user.tenant_id)]


@router.post("/departments", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DepartmentRead:
    require_permission(user, "admin.team.manage")
    return _department_read(policy_service.create_department(db, user, payload))


@router.post("/department-assignments", status_code=status.HTTP_201_CREATED)
async def assign_department(
    payload: AssignDepartmentRequest,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    require_permission(user, "admin.team.manage")
    assignment = policy_service.assign_department(db, user, payload)
    return {"id": str(assignment.id), "status": "assigned"}


@router.get("/roles", response_model=list[RoleRead])
async def list_roles(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RoleRead]:
    require_permission(user, "admin.role.manage")
    return [_role_read(db, row) for row in rbac_service.list_roles(db, user.tenant_id)]


@router.post("/roles", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
async def create_role(
    payload: RoleCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoleRead:
    require_permission(user, "admin.role.manage")
    return _role_read(db, rbac_service.create_role(db, user.tenant_id, payload))


@router.post("/role-assignments", status_code=status.HTTP_201_CREATED)
async def assign_role(
    payload: AssignRoleRequest,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    require_permission(user, "admin.role.manage")
    subject_role = rbac_service.commit_role_assignment(
        db,
        user.tenant_id,
        payload.subject_type,
        payload.subject_id,
        payload.role_id,
    )
    return {"id": str(subject_role.id), "status": "assigned"}


@router.get("/object-policies", response_model=list[ObjectAccessPolicyRead])
async def list_object_policies(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ObjectAccessPolicyRead]:
    require_permission(user, "admin.role.manage")
    return [_object_policy_read(row) for row in policy_service.list_object_policies(db, user.tenant_id)]


@router.post("/object-policies", response_model=ObjectAccessPolicyRead, status_code=status.HTTP_201_CREATED)
async def create_object_policy(
    payload: ObjectAccessPolicyCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ObjectAccessPolicyRead:
    require_permission(user, "admin.role.manage")
    return _object_policy_read(policy_service.create_object_policy(db, user, payload))


@router.get("/object-policies/evaluate", response_model=ObjectAccessDecision)
async def evaluate_object_policy(
    object_type: str,
    object_key: str,
    action: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ObjectAccessDecision:
    require_permission(user, "workflow.view")
    return policy_service.evaluate_object_access(db, user, object_type, object_key, action)


@router.get("/property-policies", response_model=list[PropertyAccessPolicyRead])
async def list_property_policies(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PropertyAccessPolicyRead]:
    require_permission(user, "admin.role.manage")
    return [_property_policy_read(row) for row in policy_service.list_property_policies(db, user.tenant_id)]


@router.post("/property-policies", response_model=PropertyAccessPolicyRead, status_code=status.HTTP_201_CREATED)
async def create_property_policy(
    payload: PropertyAccessPolicyCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PropertyAccessPolicyRead:
    require_permission(user, "admin.role.manage")
    return _property_policy_read(policy_service.create_property_policy(db, user, payload))


@router.get("/property-policies/evaluate", response_model=PropertyAccessDecision)
async def evaluate_property_policy(
    object_type: str,
    object_key: str,
    property_key: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PropertyAccessDecision:
    require_permission(user, "workflow.view")
    return policy_service.evaluate_property_access(db, user, object_type, object_key, property_key)


@router.get("/knowledge-policies", response_model=list[KnowledgeAccessPolicyRead])
async def list_knowledge_policies(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[KnowledgeAccessPolicyRead]:
    require_permission(user, "admin.role.manage")
    return [_knowledge_policy_read(row) for row in policy_service.list_knowledge_policies(db, user.tenant_id)]


@router.post("/knowledge-policies", response_model=KnowledgeAccessPolicyRead, status_code=status.HTTP_201_CREATED)
async def create_knowledge_policy(
    payload: KnowledgeAccessPolicyCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> KnowledgeAccessPolicyRead:
    require_permission(user, "admin.role.manage")
    return _knowledge_policy_read(policy_service.create_knowledge_policy(db, user, payload))


@router.get("/agent-scopes", response_model=list[AgentDataScopeRead])
async def list_agent_scopes(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AgentDataScopeRead]:
    require_permission(user, "admin.role.manage")
    return [_agent_scope_read(row) for row in policy_service.list_agent_scopes(db, user.tenant_id)]


@router.post("/agent-scopes", response_model=AgentDataScopeRead, status_code=status.HTTP_201_CREATED)
async def create_agent_scope(
    payload: AgentDataScopeCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AgentDataScopeRead:
    require_permission(user, "admin.role.manage")
    return _agent_scope_read(policy_service.create_agent_scope(db, user, payload))


@router.get("/me")
async def me(user: CurrentUser = Depends(get_current_user)) -> dict:
    return {
        "id": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "permissions": sorted(user.permissions),
    }
