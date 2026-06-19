from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentUser, get_current_user, require_permission
from app.schemas.workflows import (
    TaskLogRead,
    WorkflowCreate,
    WorkflowDetail,
    WorkflowRead,
    WorkflowRunRead,
    WorkflowRunSummary,
    WorkflowUpdate,
)
from app.services.workflows import workflow_service

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _to_read(workflow, version) -> WorkflowRead:
    return WorkflowRead(
        id=workflow.id,
        name=workflow.name,
        description=workflow.description,
        status=workflow.status,
        latest_version=workflow.latest_version,
        node_count=len(version.definition.nodes),
        edge_count=len(version.definition.edges),
    )


def _run_summary(run) -> WorkflowRunSummary:
    return WorkflowRunSummary(
        id=run.id,
        workflow_id=run.workflow_id,
        workflow_version_id=run.workflow_version_id,
        airflow_dag_id=run.airflow_dag_id,
        airflow_dag_run_id=run.airflow_dag_run_id,
        status=run.status.value if hasattr(run.status, "value") else str(run.status),
        started_at=run.started_at,
        ended_at=run.ended_at,
    )


@router.get("", response_model=list[WorkflowRead])
async def list_workflows(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WorkflowRead]:
    require_permission(user, "workflow.view")
    return [_to_read(workflow, version) for workflow, version in workflow_service.list_workflows(db, user)]


@router.post("", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    payload: WorkflowCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowRead:
    require_permission(user, "workflow.create")
    workflow = workflow_service.create_workflow(db, user, payload)
    _, version = workflow_service.get_workflow(db, user, workflow.id)
    return _to_read(workflow, version)


@router.get("/runs/{run_id}", response_model=WorkflowRunRead)
async def get_workflow_run(
    run_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowRunRead:
    require_permission(user, "workflow.monitor")
    run, tasks = workflow_service.get_run(db, user, run_id)
    return WorkflowRunRead(run=run, tasks=tasks)


@router.post("/runs/{run_id}/sync", response_model=WorkflowRunRead)
async def sync_workflow_run(
    run_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowRunRead:
    require_permission(user, "workflow.monitor")
    run, tasks = workflow_service.sync_run(db, user, run_id)
    return WorkflowRunRead(run=run, tasks=tasks)


@router.get("/runs/{run_id}/tasks/{task_id}/logs", response_model=TaskLogRead)
async def get_task_log(
    run_id: UUID,
    task_id: str,
    try_number: int = 1,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskLogRead:
    require_permission(user, "workflow.view_logs")
    content = workflow_service.get_task_log(db, user, run_id, task_id, try_number)
    return TaskLogRead(run_id=run_id, task_id=task_id, try_number=try_number, content=content)


@router.get("/{workflow_id}", response_model=WorkflowDetail)
async def get_workflow(
    workflow_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowDetail:
    require_permission(user, "workflow.view")
    workflow, version = workflow_service.get_workflow(db, user, workflow_id)
    base = _to_read(workflow, version).model_dump()
    return WorkflowDetail(**base, definition=version.definition, dag_id=version.dag_id)


@router.get("/{workflow_id}/runs", response_model=list[WorkflowRunSummary])
async def list_workflow_runs(
    workflow_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WorkflowRunSummary]:
    require_permission(user, "workflow.monitor")
    return [_run_summary(run) for run in workflow_service.list_runs(db, user, workflow_id)]


@router.put("/{workflow_id}", response_model=WorkflowRead)
async def update_workflow(
    workflow_id: UUID,
    payload: WorkflowUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowRead:
    require_permission(user, "workflow.edit")
    workflow = workflow_service.update_workflow(db, user, workflow_id, payload)
    _, version = workflow_service.get_workflow(db, user, workflow.id)
    return _to_read(workflow, version)


@router.post("/{workflow_id}/publish", response_model=WorkflowDetail)
async def publish_workflow(
    workflow_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowDetail:
    require_permission(user, "workflow.edit")
    version = workflow_service.publish_workflow(db, user, workflow_id)
    workflow, _ = workflow_service.get_workflow(db, user, workflow_id)
    base = _to_read(workflow, version).model_dump()
    return WorkflowDetail(**base, definition=version.definition, dag_id=version.dag_id)


@router.post("/{workflow_id}/run", response_model=WorkflowRunRead)
async def run_workflow(
    workflow_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowRunRead:
    require_permission(user, "workflow.run")
    run = workflow_service.run_workflow(db, user, workflow_id)
    _, tasks = workflow_service.get_run(db, user, run.id)
    return WorkflowRunRead(run=run, tasks=tasks)
