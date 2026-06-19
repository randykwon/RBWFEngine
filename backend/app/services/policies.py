from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import CurrentUser
from app.models.orm import (
    AgentDataScopeORM,
    DepartmentORM,
    KnowledgeAccessPolicyORM,
    ObjectAccessPolicyORM,
    PropertyAccessPolicyORM,
    RoleORM,
    SubjectRoleORM,
    TeamORM,
    UserDepartmentORM,
    UserORM,
    UserTeamORM,
)
from app.schemas.admin import (
    AssignDepartmentRequest,
    DepartmentCreate,
    AgentDataScopeCreate,
    KnowledgeAccessPolicyCreate,
    ObjectAccessDecision,
    ObjectAccessPolicyCreate,
    PropertyAccessDecision,
    PropertyAccessPolicyCreate,
)
from app.services.audit import audit_logger


@dataclass(frozen=True)
class SubjectRef:
    subject_type: str
    subject_id: UUID


class PolicyService:
    def list_departments(self, db: Session, tenant_id: UUID) -> list[DepartmentORM]:
        return list(db.scalars(select(DepartmentORM).where(DepartmentORM.tenant_id == tenant_id).order_by(DepartmentORM.name)))

    def create_department(self, db: Session, user: CurrentUser, payload: DepartmentCreate) -> DepartmentORM:
        if db.scalar(select(DepartmentORM).where(DepartmentORM.tenant_id == user.tenant_id, DepartmentORM.name == payload.name)):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department already exists")
        if payload.parent_department_id is not None:
            parent = db.get(DepartmentORM, payload.parent_department_id)
            if parent is None or str(parent.tenant_id) != str(user.tenant_id):
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent department not found")

        row = DepartmentORM(
            tenant_id=user.tenant_id,
            name=payload.name,
            parent_department_id=payload.parent_department_id,
        )
        db.add(row)
        db.flush()
        audit_logger.record(
            db,
            user,
            "department.create",
            "department",
            str(row.id),
            after_value={"name": row.name, "parent_department_id": str(row.parent_department_id) if row.parent_department_id else None},
        )
        db.commit()
        db.refresh(row)
        return row

    def assign_department(self, db: Session, user: CurrentUser, payload: AssignDepartmentRequest) -> UserDepartmentORM:
        target_user = db.get(UserORM, payload.user_id)
        if target_user is None or str(target_user.tenant_id) != str(user.tenant_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        department = db.get(DepartmentORM, payload.department_id)
        if department is None or str(department.tenant_id) != str(user.tenant_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
        existing = db.scalar(
            select(UserDepartmentORM).where(
                UserDepartmentORM.user_id == payload.user_id,
                UserDepartmentORM.department_id == payload.department_id,
            )
        )
        if existing is not None:
            return existing

        row = UserDepartmentORM(user_id=payload.user_id, department_id=payload.department_id)
        db.add(row)
        db.flush()
        audit_logger.record(
            db,
            user,
            "department.assign_user",
            "department",
            str(payload.department_id),
            after_value={"user_id": str(payload.user_id), "department_id": str(payload.department_id)},
        )
        db.commit()
        db.refresh(row)
        return row

    def list_object_policies(self, db: Session, tenant_id: UUID) -> list[ObjectAccessPolicyORM]:
        return list(
            db.scalars(
                select(ObjectAccessPolicyORM)
                .where(ObjectAccessPolicyORM.tenant_id == tenant_id)
                .order_by(ObjectAccessPolicyORM.object_type, ObjectAccessPolicyORM.object_key, ObjectAccessPolicyORM.action)
            )
        )

    def create_object_policy(self, db: Session, user: CurrentUser, payload: ObjectAccessPolicyCreate) -> ObjectAccessPolicyORM:
        self._ensure_subject_exists(db, user.tenant_id, payload.subject_type, payload.subject_id)
        existing = db.scalar(
            select(ObjectAccessPolicyORM).where(
                ObjectAccessPolicyORM.tenant_id == user.tenant_id,
                ObjectAccessPolicyORM.object_type == payload.object_type,
                ObjectAccessPolicyORM.object_key == payload.object_key,
                ObjectAccessPolicyORM.action == payload.action,
                ObjectAccessPolicyORM.subject_type == payload.subject_type,
                ObjectAccessPolicyORM.subject_id == payload.subject_id,
            )
        )
        if existing is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Object policy already exists")

        row = ObjectAccessPolicyORM(tenant_id=user.tenant_id, **payload.model_dump())
        db.add(row)
        db.flush()
        audit_logger.record(
            db,
            user,
            "policy.object.create",
            "object_access_policy",
            str(row.id),
            after_value=payload.model_dump(mode="json"),
        )
        db.commit()
        db.refresh(row)
        return row

    def list_property_policies(self, db: Session, tenant_id: UUID) -> list[PropertyAccessPolicyORM]:
        return list(
            db.scalars(
                select(PropertyAccessPolicyORM)
                .where(PropertyAccessPolicyORM.tenant_id == tenant_id)
                .order_by(PropertyAccessPolicyORM.object_type, PropertyAccessPolicyORM.object_key, PropertyAccessPolicyORM.property_key)
            )
        )

    def create_property_policy(
        self,
        db: Session,
        user: CurrentUser,
        payload: PropertyAccessPolicyCreate,
    ) -> PropertyAccessPolicyORM:
        self._ensure_subject_exists(db, user.tenant_id, payload.subject_type, payload.subject_id)
        existing = db.scalar(
            select(PropertyAccessPolicyORM).where(
                PropertyAccessPolicyORM.tenant_id == user.tenant_id,
                PropertyAccessPolicyORM.object_type == payload.object_type,
                PropertyAccessPolicyORM.object_key == payload.object_key,
                PropertyAccessPolicyORM.property_key == payload.property_key,
                PropertyAccessPolicyORM.subject_type == payload.subject_type,
                PropertyAccessPolicyORM.subject_id == payload.subject_id,
            )
        )
        if existing is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Property policy already exists")

        row = PropertyAccessPolicyORM(tenant_id=user.tenant_id, **payload.model_dump())
        db.add(row)
        db.flush()
        audit_logger.record(
            db,
            user,
            "policy.property.create",
            "property_access_policy",
            str(row.id),
            after_value=payload.model_dump(mode="json"),
        )
        db.commit()
        db.refresh(row)
        return row

    def list_knowledge_policies(self, db: Session, tenant_id: UUID) -> list[KnowledgeAccessPolicyORM]:
        return list(
            db.scalars(
                select(KnowledgeAccessPolicyORM)
                .where(KnowledgeAccessPolicyORM.tenant_id == tenant_id)
                .order_by(KnowledgeAccessPolicyORM.knowledge_type, KnowledgeAccessPolicyORM.knowledge_key)
            )
        )

    def create_knowledge_policy(
        self,
        db: Session,
        user: CurrentUser,
        payload: KnowledgeAccessPolicyCreate,
    ) -> KnowledgeAccessPolicyORM:
        self._ensure_subject_exists(db, user.tenant_id, payload.subject_type, payload.subject_id)
        existing = db.scalar(
            select(KnowledgeAccessPolicyORM).where(
                KnowledgeAccessPolicyORM.tenant_id == user.tenant_id,
                KnowledgeAccessPolicyORM.knowledge_type == payload.knowledge_type,
                KnowledgeAccessPolicyORM.knowledge_key == payload.knowledge_key,
                KnowledgeAccessPolicyORM.action == payload.action,
                KnowledgeAccessPolicyORM.subject_type == payload.subject_type,
                KnowledgeAccessPolicyORM.subject_id == payload.subject_id,
            )
        )
        if existing is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Knowledge policy already exists")
        row = KnowledgeAccessPolicyORM(tenant_id=user.tenant_id, **payload.model_dump())
        db.add(row)
        db.flush()
        audit_logger.record(
            db,
            user,
            "policy.knowledge.create",
            "knowledge_access_policy",
            str(row.id),
            after_value=payload.model_dump(mode="json"),
        )
        db.commit()
        db.refresh(row)
        return row

    def list_agent_scopes(self, db: Session, tenant_id: UUID) -> list[AgentDataScopeORM]:
        return list(
            db.scalars(
                select(AgentDataScopeORM)
                .where(AgentDataScopeORM.tenant_id == tenant_id)
                .order_by(AgentDataScopeORM.agent_key, AgentDataScopeORM.object_type, AgentDataScopeORM.object_key)
            )
        )

    def create_agent_scope(self, db: Session, user: CurrentUser, payload: AgentDataScopeCreate) -> AgentDataScopeORM:
        existing = db.scalar(
            select(AgentDataScopeORM).where(
                AgentDataScopeORM.tenant_id == user.tenant_id,
                AgentDataScopeORM.agent_key == payload.agent_key,
                AgentDataScopeORM.object_type == payload.object_type,
                AgentDataScopeORM.object_key == payload.object_key,
                AgentDataScopeORM.action == payload.action,
            )
        )
        if existing is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Agent scope already exists")
        row = AgentDataScopeORM(tenant_id=user.tenant_id, **payload.model_dump())
        db.add(row)
        db.flush()
        audit_logger.record(
            db,
            user,
            "policy.agent_scope.create",
            "agent_data_scope",
            str(row.id),
            after_value=payload.model_dump(mode="json"),
        )
        db.commit()
        db.refresh(row)
        return row

    def evaluate_agent_scope(
        self,
        db: Session,
        tenant_id: UUID,
        agent_key: str,
        object_type: str,
        object_key: str,
        action: str,
    ) -> ObjectAccessDecision:
        scopes = list(
            db.scalars(
                select(AgentDataScopeORM).where(
                    AgentDataScopeORM.tenant_id == tenant_id,
                    AgentDataScopeORM.agent_key == agent_key,
                    AgentDataScopeORM.object_type == object_type,
                    AgentDataScopeORM.object_key == object_key,
                    AgentDataScopeORM.action == action,
                )
            )
        )
        deny = next((scope for scope in scopes if scope.effect == "deny"), None)
        if deny is not None:
            return ObjectAccessDecision(
                object_type=object_type,
                object_key=object_key,
                action=action,
                allowed=False,
                matched_policy_id=UUID(str(deny.id)),
                reason="agent_explicit_deny",
            )
        allow = next((scope for scope in scopes if scope.effect == "allow"), None)
        if allow is not None:
            return ObjectAccessDecision(
                object_type=object_type,
                object_key=object_key,
                action=action,
                allowed=True,
                matched_policy_id=UUID(str(allow.id)),
                reason="agent_explicit_allow",
            )
        return ObjectAccessDecision(
            object_type=object_type,
            object_key=object_key,
            action=action,
            allowed=False,
            reason="agent_no_matching_scope",
        )

    def evaluate_object_access(
        self,
        db: Session,
        user: CurrentUser,
        object_type: str,
        object_key: str,
        action: str,
    ) -> ObjectAccessDecision:
        subjects = self._subjects_for_user(db, user)
        policies = list(
            db.scalars(
                select(ObjectAccessPolicyORM).where(
                    ObjectAccessPolicyORM.tenant_id == user.tenant_id,
                    ObjectAccessPolicyORM.object_type == object_type,
                    ObjectAccessPolicyORM.object_key == object_key,
                    ObjectAccessPolicyORM.action == action,
                )
            )
        )
        matching = [policy for policy in policies if self._policy_matches(policy.subject_type, policy.subject_id, subjects)]
        deny = next((policy for policy in matching if policy.effect == "deny"), None)
        if deny is not None:
            return ObjectAccessDecision(
                object_type=object_type,
                object_key=object_key,
                action=action,
                allowed=False,
                matched_policy_id=UUID(str(deny.id)),
                reason="explicit_deny",
            )
        allow = next((policy for policy in matching if policy.effect == "allow"), None)
        if allow is not None:
            return ObjectAccessDecision(
                object_type=object_type,
                object_key=object_key,
                action=action,
                allowed=True,
                matched_policy_id=UUID(str(allow.id)),
                reason="explicit_allow",
            )
        return ObjectAccessDecision(
            object_type=object_type,
            object_key=object_key,
            action=action,
            allowed=False,
            reason="no_matching_policy",
        )

    def evaluate_property_access(
        self,
        db: Session,
        user: CurrentUser,
        object_type: str,
        object_key: str,
        property_key: str,
    ) -> PropertyAccessDecision:
        subjects = self._subjects_for_user(db, user)
        policies = list(
            db.scalars(
                select(PropertyAccessPolicyORM).where(
                    PropertyAccessPolicyORM.tenant_id == user.tenant_id,
                    PropertyAccessPolicyORM.object_type == object_type,
                    PropertyAccessPolicyORM.object_key == object_key,
                    PropertyAccessPolicyORM.property_key == property_key,
                )
            )
        )
        matching = [policy for policy in policies if self._policy_matches(policy.subject_type, policy.subject_id, subjects)]
        hidden = next((policy for policy in matching if policy.visibility == "hidden"), None)
        if hidden is not None:
            return self._property_decision(hidden)
        masked = next((policy for policy in matching if policy.visibility == "masked"), None)
        if masked is not None:
            return self._property_decision(masked)
        visible = next((policy for policy in matching if policy.visibility == "visible"), None)
        if visible is not None:
            return self._property_decision(visible)
        return PropertyAccessDecision(
            object_type=object_type,
            object_key=object_key,
            property_key=property_key,
            visibility="hidden",
            mask_strategy=None,
            matched_policy_id=None,
        )

    def enforce_workflow_definition(self, db: Session, user: CurrentUser, definition: object) -> None:
        denied: list[str] = []
        for node in getattr(definition, "nodes", []):
            config = getattr(node, "config", {}) or {}
            for object_ref in config.get("object_refs", []):
                object_type = str(object_ref.get("object_type", "table"))
                object_key = str(object_ref.get("object_key", ""))
                action = str(object_ref.get("action", "read"))
                if not object_key:
                    continue
                decision = self.evaluate_object_access(db, user, object_type, object_key, action)
                if not decision.allowed:
                    denied.append(f"{node.id}:{object_type}:{object_key}:{action}:{decision.reason}")
                if getattr(node, "node_type", "") == "agent":
                    agent_key = str(config.get("agent_key", node.id))
                    agent_decision = self.evaluate_agent_scope(db, user.tenant_id, agent_key, object_type, object_key, action)
                    if not agent_decision.allowed:
                        denied.append(f"{node.id}:agent:{agent_key}:{object_type}:{object_key}:{action}:{agent_decision.reason}")

            for property_ref in config.get("property_refs", []):
                object_type = str(property_ref.get("object_type", "table"))
                object_key = str(property_ref.get("object_key", ""))
                property_key = str(property_ref.get("property_key", ""))
                required_visibility = str(property_ref.get("required_visibility", "visible"))
                if not object_key or not property_key:
                    continue
                decision = self.evaluate_property_access(db, user, object_type, object_key, property_key)
                if not self._visibility_satisfies(decision.visibility, required_visibility):
                    denied.append(
                        f"{node.id}:{object_type}:{object_key}.{property_key}:"
                        f"requires_{required_visibility}:got_{decision.visibility}"
                    )

        if denied:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"message": "Workflow runtime policy denied", "violations": denied},
            )

    def _property_decision(self, policy: PropertyAccessPolicyORM) -> PropertyAccessDecision:
        return PropertyAccessDecision(
            object_type=policy.object_type,
            object_key=policy.object_key,
            property_key=policy.property_key,
            visibility=policy.visibility,
            mask_strategy=policy.mask_strategy,
            matched_policy_id=UUID(str(policy.id)),
        )

    def _visibility_satisfies(self, actual: str, required: str) -> bool:
        rank = {"hidden": 0, "masked": 1, "visible": 2}
        return rank.get(actual, 0) >= rank.get(required, 2)

    def _subjects_for_user(self, db: Session, user: CurrentUser) -> set[SubjectRef]:
        subjects = {SubjectRef("user", user.id)}
        team_ids = db.scalars(select(UserTeamORM.team_id).where(UserTeamORM.user_id == user.id))
        for team_id in team_ids:
            subjects.add(SubjectRef("team", UUID(str(team_id))))
        department_ids = db.scalars(select(UserDepartmentORM.department_id).where(UserDepartmentORM.user_id == user.id))
        for department_id in department_ids:
            for inherited_department_id in self._department_with_ancestors(db, UUID(str(department_id)), user.tenant_id):
                subjects.add(SubjectRef("department", inherited_department_id))
        role_ids = db.scalars(
            select(SubjectRoleORM.role_id).where(
                SubjectRoleORM.tenant_id == user.tenant_id,
                SubjectRoleORM.subject_type == "user",
                SubjectRoleORM.subject_id == user.id,
            )
        )
        for role_id in role_ids:
            subjects.add(SubjectRef("role", UUID(str(role_id))))
        return subjects

    def _department_with_ancestors(self, db: Session, department_id: UUID, tenant_id: UUID) -> list[UUID]:
        ids: list[UUID] = []
        visited: set[UUID] = set()
        current_id: UUID | None = department_id
        while current_id is not None and current_id not in visited:
            visited.add(current_id)
            department = db.get(DepartmentORM, current_id)
            if department is None or str(department.tenant_id) != str(tenant_id):
                break
            ids.append(UUID(str(department.id)))
            current_id = UUID(str(department.parent_department_id)) if department.parent_department_id else None
        return ids

    def _policy_matches(self, subject_type: str, subject_id: UUID, subjects: set[SubjectRef]) -> bool:
        return SubjectRef(subject_type, UUID(str(subject_id))) in subjects

    def _ensure_subject_exists(self, db: Session, tenant_id: UUID, subject_type: str, subject_id: UUID) -> None:
        if subject_type == "user":
            subject = db.get(UserORM, subject_id)
        elif subject_type == "team":
            subject = db.get(TeamORM, subject_id)
        elif subject_type == "department":
            subject = db.get(DepartmentORM, subject_id)
        elif subject_type == "role":
            subject = db.get(RoleORM, subject_id)
        else:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid subject type")
        if subject is None or str(subject.tenant_id) != str(tenant_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")


policy_service = PolicyService()
