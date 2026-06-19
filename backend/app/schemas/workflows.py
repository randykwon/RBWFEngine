from __future__ import annotations

from typing import Any
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.domain import WorkflowDefinition, WorkflowRun, WorkflowStatus


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    definition: WorkflowDefinition = Field(default_factory=WorkflowDefinition)


class WorkflowUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    definition: WorkflowDefinition | None = None


class WorkflowRead(BaseModel):
    id: UUID
    name: str
    description: str | None
    status: WorkflowStatus
    latest_version: int
    node_count: int
    edge_count: int


class WorkflowDetail(WorkflowRead):
    definition: WorkflowDefinition
    dag_id: str | None = None


class WorkflowRunRead(BaseModel):
    run: WorkflowRun
    tasks: list[dict[str, Any]]


class WorkflowRunSummary(BaseModel):
    id: UUID
    workflow_id: UUID
    workflow_version_id: UUID
    airflow_dag_id: str
    airflow_dag_run_id: str
    status: str
    started_at: datetime
    ended_at: datetime | None = None


class TaskLogRead(BaseModel):
    run_id: UUID
    task_id: str
    try_number: int
    content: str
