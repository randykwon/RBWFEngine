from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import Select, desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import CurrentUser
from app.models.domain import RunStatus, Workflow, WorkflowRun, WorkflowStatus, WorkflowVersion, utcnow
from app.models.orm import WorkflowORM, WorkflowRunORM, WorkflowVersionORM
from app.schemas.workflows import WorkflowCreate, WorkflowUpdate
from app.services.airflow_client import airflow_client
from app.services.audit import audit_logger
from app.services.dag_compiler import DagDeploymentService, dag_compiler
from app.services.mappers import workflow_from_orm, workflow_run_from_orm, workflow_version_from_orm
from app.services.policies import policy_service


class WorkflowService:
    def list_workflows(self, db: Session, user: CurrentUser) -> list[tuple[Workflow, WorkflowVersion]]:
        result: list[tuple[Workflow, WorkflowVersion]] = []
        statement = select(WorkflowORM).where(WorkflowORM.tenant_id == user.tenant_id).order_by(desc(WorkflowORM.updated_at))
        for row in db.scalars(statement):
            workflow = workflow_from_orm(row)
            result.append((workflow, self._latest_version(db, workflow.id)))
        return result

    def create_workflow(self, db: Session, user: CurrentUser, payload: WorkflowCreate) -> Workflow:
        workflow_row = WorkflowORM(
            tenant_id=user.tenant_id,
            name=payload.name,
            description=payload.description,
            owner_user_id=user.id,
        )
        db.add(workflow_row)
        db.flush()

        version_row = WorkflowVersionORM(
            workflow_id=workflow_row.id,
            version=1,
            definition=payload.definition.model_dump(mode="json"),
        )
        db.add(version_row)
        db.flush()

        workflow = workflow_from_orm(workflow_row)
        audit_logger.record(db, user, "workflow.create", "workflow", str(workflow.id), after_value=workflow.model_dump(mode="json"))
        db.commit()
        return workflow

    def get_workflow(self, db: Session, user: CurrentUser, workflow_id: UUID) -> tuple[Workflow, WorkflowVersion]:
        workflow = self._get_owned_workflow(db, user, workflow_id)
        return workflow, self._latest_version(db, workflow_id)

    def update_workflow(self, db: Session, user: CurrentUser, workflow_id: UUID, payload: WorkflowUpdate) -> Workflow:
        workflow_row = self._get_owned_workflow_row(db, user, workflow_id)
        workflow = workflow_from_orm(workflow_row)
        before = workflow.model_dump(mode="json")

        if payload.name is not None:
            workflow_row.name = payload.name
        if payload.description is not None:
            workflow_row.description = payload.description
        workflow_row.updated_at = utcnow()

        if payload.definition is not None:
            workflow_row.latest_version += 1
            version_row = WorkflowVersionORM(
                workflow_id=workflow_row.id,
                version=workflow_row.latest_version,
                definition=payload.definition.model_dump(mode="json"),
            )
            db.add(version_row)

        db.flush()
        workflow = workflow_from_orm(workflow_row)
        audit_logger.record(
            db,
            user,
            "workflow.update",
            "workflow",
            str(workflow.id),
            before_value=before,
            after_value=workflow.model_dump(mode="json"),
        )
        db.commit()
        return workflow

    def publish_workflow(self, db: Session, user: CurrentUser, workflow_id: UUID) -> WorkflowVersion:
        workflow_row = self._get_owned_workflow_row(db, user, workflow_id)
        workflow = workflow_from_orm(workflow_row)
        version_row = self._latest_version_row(db, workflow_id)
        version = workflow_version_from_orm(version_row)
        try:
            compiled_dag = dag_compiler.compile(workflow, version)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

        deployment_path = DagDeploymentService(get_settings().dag_repository_path).deploy(compiled_dag)
        dag_id = compiled_dag.dag_id
        version_row.dag_id = dag_id
        version_row.is_published = True
        workflow_row.status = WorkflowStatus.PUBLISHED.value
        workflow_row.updated_at = utcnow()
        db.flush()
        version = workflow_version_from_orm(version_row)
        audit_logger.record(
            db,
            user,
            "workflow.publish",
            "workflow",
            str(workflow.id),
            after_value={
                "version": version.version,
                "dag_id": dag_id,
                "dag_file": str(deployment_path),
            },
        )
        db.commit()
        return version

    def run_workflow(self, db: Session, user: CurrentUser, workflow_id: UUID) -> WorkflowRun:
        workflow = self._get_owned_workflow(db, user, workflow_id)
        version = self._latest_version(db, workflow_id)
        if not version.is_published or not version.dag_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Workflow must be published before it can run",
            )
        policy_service.enforce_workflow_definition(db, user, version.definition)
        dag_run_id = airflow_client.trigger_dag(
            version.dag_id,
            {"workflow_id": str(workflow.id), "workflow_version_id": str(version.id)},
        )
        run_row = WorkflowRunORM(
            workflow_id=workflow.id,
            workflow_version_id=version.id,
            airflow_dag_id=version.dag_id,
            airflow_dag_run_id=dag_run_id,
            status=RunStatus.RUNNING.value,
        )
        db.add(run_row)
        db.flush()
        run = workflow_run_from_orm(run_row)
        audit_logger.record(
            db,
            user,
            "workflow.run",
            "workflow",
            str(workflow.id),
            after_value={"run_id": str(run.id), "airflow_dag_run_id": dag_run_id},
        )
        db.commit()
        return run

    def list_runs(self, db: Session, user: CurrentUser, workflow_id: UUID | None = None) -> list[WorkflowRun]:
        statement = select(WorkflowRunORM).order_by(desc(WorkflowRunORM.started_at))
        if workflow_id is not None:
            self._get_owned_workflow(db, user, workflow_id)
            statement = statement.where(WorkflowRunORM.workflow_id == workflow_id)

        runs: list[WorkflowRun] = []
        for row in db.scalars(statement):
            run = workflow_run_from_orm(row)
            try:
                self._get_owned_workflow(db, user, run.workflow_id)
            except HTTPException:
                continue
            runs.append(run)
        return runs

    def get_run(self, db: Session, user: CurrentUser, run_id: UUID) -> tuple[WorkflowRun, list[dict]]:
        run_row = db.get(WorkflowRunORM, run_id)
        if run_row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
        run = workflow_run_from_orm(run_row)
        self._get_owned_workflow(db, user, run.workflow_id)
        tasks = airflow_client.get_task_instances(run.airflow_dag_id, run.airflow_dag_run_id)
        return run, tasks

    def sync_run(self, db: Session, user: CurrentUser, run_id: UUID) -> tuple[WorkflowRun, list[dict]]:
        run_row = db.get(WorkflowRunORM, run_id)
        if run_row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
        run = workflow_run_from_orm(run_row)
        self._get_owned_workflow(db, user, run.workflow_id)

        dag_run = airflow_client.get_dag_run(run.airflow_dag_id, run.airflow_dag_run_id)
        airflow_state = dag_run.get("state") or dag_run.get("status")
        run_row.status = self._map_airflow_state(str(airflow_state or run.status))
        if run_row.status in {RunStatus.SUCCESS.value, RunStatus.FAILED.value}:
            run_row.ended_at = utcnow()
        db.commit()
        db.refresh(run_row)
        return self.get_run(db, user, UUID(str(run_row.id)))

    def get_task_log(
        self,
        db: Session,
        user: CurrentUser,
        run_id: UUID,
        task_id: str,
        try_number: int = 1,
    ) -> str:
        run, _ = self.get_run(db, user, run_id)
        return airflow_client.get_task_log(
            run.airflow_dag_id,
            run.airflow_dag_run_id,
            task_id,
            try_number,
        )

    def _latest_version(self, db: Session, workflow_id: UUID) -> WorkflowVersion:
        return workflow_version_from_orm(self._latest_version_row(db, workflow_id))

    def _latest_version_row(self, db: Session, workflow_id: UUID) -> WorkflowVersionORM:
        statement: Select[tuple[WorkflowVersionORM]] = (
            select(WorkflowVersionORM)
            .where(WorkflowVersionORM.workflow_id == workflow_id)
            .order_by(desc(WorkflowVersionORM.version))
            .limit(1)
        )
        version = db.scalar(statement)
        if version is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow version not found")
        return version

    def _get_owned_workflow(self, db: Session, user: CurrentUser, workflow_id: UUID) -> Workflow:
        return workflow_from_orm(self._get_owned_workflow_row(db, user, workflow_id))

    def _get_owned_workflow_row(self, db: Session, user: CurrentUser, workflow_id: UUID) -> WorkflowORM:
        workflow = db.get(WorkflowORM, workflow_id)
        if workflow is None or str(workflow.tenant_id) != str(user.tenant_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")
        return workflow

    def _map_airflow_state(self, state: str) -> str:
        normalized = state.lower()
        if normalized in {"success"}:
            return RunStatus.SUCCESS.value
        if normalized in {"failed", "upstream_failed"}:
            return RunStatus.FAILED.value
        if normalized in {"queued", "scheduled"}:
            return RunStatus.QUEUED.value
        return RunStatus.RUNNING.value


workflow_service = WorkflowService()
