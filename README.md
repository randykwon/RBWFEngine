# RBWFEngine

Airflow-based workflow engine with production-grade workflow management, RBAC, audit logging, and a customer admin console.

## Current Scope

- Backend FastAPI shell
- Demo RBAC permission guard
- DB-backed users, teams, roles, permissions, and role assignments
- Workflow CRUD, publish, run, monitor APIs
- SQLAlchemy persistence layer
- Alembic migration baseline
- Deterministic Airflow DAG file generation into `airflow/dags`
- Airflow client boundary with mock mode and REST mode
- Run list, run sync, and task log APIs
- Request ID propagation and standard error envelope
- Audit log recording
- Department hierarchy and user-to-department assignment
- Object-level access policies
- Property-level visibility and masking policies
- Knowledge access policy foundation
- Agent data scope foundation
- Runtime workflow policy enforcement before DAG trigger
- Database-backed readiness and operational metrics endpoint
- React/Vite MVP console
- Local Docker Compose for PostgreSQL, Redis, and Airflow dependencies

## Local Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

The default backend database is local SQLite: `backend/rbwf_local.db`.
Generated DAG files are written to `airflow/dags` by default.

For PostgreSQL, start local services and set:

```bash
docker compose up -d postgres redis
export RBWF_DATABASE_URL="postgresql+psycopg://rbwf:rbwf@localhost:5432/rbwf"
cd backend
alembic upgrade head
uvicorn app.main:app --reload
```

## Local Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Verification

```bash
backend/.venv/bin/pytest backend/tests
backend/.venv/bin/ruff check backend/app backend/tests backend/migrations
cd frontend && npm run build
```

## Docker Compose Profiles

Infrastructure only:

```bash
docker compose --profile infra up -d
```

API and frontend:

```bash
docker compose --profile app up --build
```

Airflow local runtime:

```bash
docker compose --profile airflow up
```

## Demo Roles

The MVP uses the `x-demo-role` header until OIDC is wired.

- `admin`: full Phase 1 permissions
- `operator`: view, monitor, run
- `viewer`: view and monitor only

You can also pass `x-user-email` after creating a user and assigning roles through the Admin API.

## Development Roadmap

- Phase 1: Workflow CRUD, publish/run/monitor, RBAC, audit, Docker MVP.
- Phase 2: Data-aware policy engine for departments, objects, properties, knowledge, and agent scopes.
- Phase 3: Production readiness with real auth, observability, CI/CD, hardened Airflow integration, and staging deployment.

Next phase plan: `docs/phase-3-production-readiness-plan.md`.
