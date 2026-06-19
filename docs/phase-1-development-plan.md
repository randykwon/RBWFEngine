# Phase 1 Production MVP Development Plan

## Goal

Deliver an operational MVP that can create, publish, run, and monitor Airflow-backed workflows with basic RBAC and audit logging.

## Backend Workstreams

1. Platform foundation
   - FastAPI app factory
   - Environment-based settings
   - SQLAlchemy session management
   - Alembic migration baseline
   - Health, readiness, version endpoints
   - Request tracing and structured error model

2. Identity and RBAC
   - Tenant, organization, department, team, user models
   - OIDC integration
   - Role and permission persistence
   - Permission guard middleware/dependency
   - User, team, role, permission management APIs
   - User/team role assignment APIs

3. Workflow domain
   - Workflow, version, node, edge models
   - PostgreSQL-compatible ORM models
   - Workflow CRUD
   - Definition validation
   - Publish lifecycle

4. Airflow integration
   - Airflow REST API client with mock/local mode
   - DAG compiler
   - DAG repository deployment strategy
   - Generated DAG file deployment into `airflow/dags`
   - DAG run trigger, task status, logs

5. Audit
   - Append-only event schema
   - Workflow and admin event capture
   - Audit query API

## Frontend Workstreams

1. App shell
   - Auth-aware layout
   - Navigation
   - API client
   - Common loading and error states

2. Workflow console
   - Workflow list
   - Workflow detail
   - Publish and run actions

3. Builder
   - Node palette
   - Canvas
   - Node configuration panel
   - Validation feedback

4. Monitoring
   - Run list
   - Task status timeline
   - Log viewer

5. Admin MVP
   - Permission list
   - User/role management placeholder
   - Audit explorer

## Acceptance Criteria

- A user with `workflow.create` can create a workflow.
- A user with `workflow.edit` can publish a workflow and receive a DAG ID.
- A user with `workflow.run` can trigger a DAG run.
- A user with `workflow.monitor` can inspect run/task status.
- Unauthorized roles receive `403`.
- Admin can create users and roles, then assign roles to users or teams.
- Workflow create, update, publish, and run events are written to audit logs.
- Workflow and audit data is persisted through SQLAlchemy.
- Publishing a workflow creates a deterministic Airflow DAG file.
- Workflow runs can be listed, synced, and inspected for task logs.
- API errors use a standard envelope with request id propagation.
- Frontend can exercise the end-to-end happy path against the backend.

## Remaining Phase 1 Deepening Items

- Replace demo header auth with OIDC/JWT verification.
- Add organization and department hierarchy beyond team-level RBAC.
- Add richer Airflow health checks and DAG import error surfacing.
- Add end-to-end browser tests for Builder, Admin, and Monitoring.
- Add CI pipeline and image publishing.
