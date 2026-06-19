from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WorkflowStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class RunStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class WorkflowNode(BaseModel):
    id: str
    node_type: str
    name: str
    config: dict[str, Any] = Field(default_factory=dict)


class WorkflowEdge(BaseModel):
    id: str
    source_node_id: str
    target_node_id: str


class WorkflowDefinition(BaseModel):
    nodes: list[WorkflowNode] = Field(default_factory=list)
    edges: list[WorkflowEdge] = Field(default_factory=list)


class Workflow(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    name: str
    description: str | None = None
    owner_user_id: UUID
    status: WorkflowStatus = WorkflowStatus.DRAFT
    latest_version: int = 1
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class WorkflowVersion(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    version: int
    definition: WorkflowDefinition
    dag_id: str | None = None
    is_published: bool = False
    created_at: datetime = Field(default_factory=utcnow)


class WorkflowRun(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    workflow_version_id: UUID
    airflow_dag_id: str
    airflow_dag_run_id: str
    status: RunStatus = RunStatus.QUEUED
    started_at: datetime = Field(default_factory=utcnow)
    ended_at: datetime | None = None


class AuditEvent(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    actor_user_id: UUID
    action: str
    resource_type: str
    resource_id: str
    before_value: dict[str, Any] | None = None
    after_value: dict[str, Any] | None = None
    request_id: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
