from __future__ import annotations

from uuid import UUID

from app.models.domain import (
    AuditEvent,
    RunStatus,
    Workflow,
    WorkflowDefinition,
    WorkflowRun,
    WorkflowStatus,
    WorkflowVersion,
)
from app.models.orm import AuditEventORM, WorkflowORM, WorkflowRunORM, WorkflowVersionORM


def workflow_from_orm(row: WorkflowORM) -> Workflow:
    return Workflow(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        name=row.name,
        description=row.description,
        owner_user_id=UUID(str(row.owner_user_id)),
        status=WorkflowStatus(row.status),
        latest_version=row.latest_version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def workflow_version_from_orm(row: WorkflowVersionORM) -> WorkflowVersion:
    return WorkflowVersion(
        id=UUID(str(row.id)),
        workflow_id=UUID(str(row.workflow_id)),
        version=row.version,
        definition=WorkflowDefinition.model_validate(row.definition),
        dag_id=row.dag_id,
        is_published=row.is_published,
        created_at=row.created_at,
    )


def workflow_run_from_orm(row: WorkflowRunORM) -> WorkflowRun:
    return WorkflowRun(
        id=UUID(str(row.id)),
        workflow_id=UUID(str(row.workflow_id)),
        workflow_version_id=UUID(str(row.workflow_version_id)),
        airflow_dag_id=row.airflow_dag_id,
        airflow_dag_run_id=row.airflow_dag_run_id,
        status=RunStatus(row.status),
        started_at=row.started_at,
        ended_at=row.ended_at,
    )


def audit_event_from_orm(row: AuditEventORM) -> AuditEvent:
    return AuditEvent(
        id=UUID(str(row.id)),
        tenant_id=UUID(str(row.tenant_id)),
        actor_user_id=UUID(str(row.actor_user_id)),
        action=row.action,
        resource_type=row.resource_type,
        resource_id=row.resource_id,
        before_value=row.before_value,
        after_value=row.after_value,
        request_id=row.request_id,
        created_at=row.created_at,
    )
