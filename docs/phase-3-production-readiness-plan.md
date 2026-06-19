# Phase 3 Production Readiness Plan

## Goal

Move RBWFEngine from a functional policy-aware MVP into a production-ready workflow platform that can be deployed, observed, secured, and operated by customer administrators.

## Phase 3 Outcomes

- Real identity integration replaces demo headers.
- Runtime policy enforcement is observable, auditable, and testable.
- Airflow integration can run in mock mode, local Docker mode, and real REST mode.
- Admin console supports day-2 operations for users, roles, policies, agents, and audit investigation.
- CI validates backend, frontend, migrations, Docker builds, and security checks.
- Deployment manifests and operational runbooks are ready for staging.

## Workstream 1: Identity and Tenant Resolution

### Scope

- Add OIDC/JWT verification middleware.
- Resolve tenant, user, roles, teams, departments, and organization context from authenticated claims.
- Keep demo headers only behind an explicit local/dev setting.
- Add auth configuration for issuer, audience, JWKS URL, clock skew, and claim mapping.
- Add tests for valid token, expired token, unknown tenant, disabled user, and missing permission.

### Acceptance Criteria

- Requests without a valid token are rejected outside local mode.
- Tenant id is resolved per request and cannot be spoofed by headers.
- Existing permission guards continue to work with authenticated identities.
- Demo auth is disabled by default in production settings.

## Workstream 2: Policy Engine Completion

### Scope

- Add organization units above departments.
- Add policy update/delete APIs with before/after audit records.
- Add list filters and pagination for all policy endpoints.
- Add knowledge policy evaluation.
- Enforce knowledge policies in future retrieval/agent context paths.
- Add bulk policy import/export with dry-run validation.
- Add a policy simulation endpoint for admin troubleshooting.

### Acceptance Criteria

- Admin can update and delete policies safely.
- Every policy mutation records audit before/after values.
- Policy list APIs support filters by subject, object, action, effect, and created date.
- Policy simulation returns matched policies, final decision, and explanation.

## Workstream 3: Airflow Runtime Integration

### Scope

- Harden Airflow REST client with retries, timeouts, and structured errors.
- Add DAG import health and parse-error visibility.
- Add DAG pause/unpause support.
- Add run cancellation and retry APIs.
- Add real Airflow log proxy with permission checks.
- Add integration tests against the Docker Airflow profile.

### Acceptance Criteria

- Published DAGs are verified as importable by Airflow.
- Run status sync maps Airflow states deterministically.
- Failed Airflow calls produce actionable error envelopes.
- Admin/operator can cancel and retry runs based on permissions.

## Workstream 4: Observability and Operations

### Scope

- Add structured JSON logging.
- Add request, workflow, policy, and Airflow correlation IDs.
- Add Prometheus-compatible `/metrics` exposition.
- Add OpenTelemetry trace hooks.
- Add health/readiness split for DB, Airflow, Redis, and migration status.
- Add operational audit filters and export.

### Acceptance Criteria

- Logs include request id, tenant id, actor id, action, resource, and status.
- Metrics expose request latency, error count, workflow run count, policy deny count, and Airflow call latency.
- `/ready` fails when required dependencies are unavailable.
- Audit log can be searched by actor, action, resource, and time range.

## Workstream 5: Frontend Admin Console Hardening

### Scope

- Add authenticated user context and permission-aware navigation.
- Add policy search, filters, edit, delete, and simulation views.
- Add workflow detail and run detail pages.
- Add Airflow DAG import/run diagnostics.
- Add audit event detail drawer with before/after diff.
- Add loading, empty, error, and conflict states for all admin operations.

### Acceptance Criteria

- Users only see navigation/actions allowed by their permissions.
- Admins can manage policies without direct API calls.
- Operators can investigate workflow run failures from the UI.
- Audit details are readable and diffable.

## Workstream 6: CI/CD and Deployment

### Scope

- Add GitHub Actions workflow for backend tests, ruff, frontend build, and Docker builds.
- Add Alembic migration check.
- Add dependency vulnerability checks.
- Add Docker image tags for backend/frontend.
- Add staging deployment manifests.
- Add environment variable documentation.

### Acceptance Criteria

- Pull requests fail when tests, lint, build, migration, or Docker checks fail.
- Staging deployment can be bootstrapped from documented environment variables.
- Images are reproducible from GitHub Actions.

## Recommended Implementation Order

1. CI workflow and migration checks.
2. Production settings split and demo-auth gate.
3. OIDC/JWT verification.
4. Policy update/delete/filter/simulation APIs.
5. Airflow REST hardening and DAG import diagnostics.
6. Structured logs and Prometheus metrics.
7. Admin console hardening.
8. Staging deployment manifests and runbook.

## First Development Sprint

### Sprint Goal

Make the repository safe for continuous development and prepare the security boundary for real authentication.

### Tasks

- Add `.github/workflows/ci.yml`. Done.
- Add backend migration head check in CI. Done.
- Add Docker Compose build validation in CI. Done.
- Add `RBWF_ENABLE_DEMO_AUTH` setting and disable demo headers when false. Done.
- Add test coverage for demo-auth disabled mode. Done.
- Add production `.env.example` entries for auth and observability settings. Done.
- Document local, Docker, and production auth modes.

### Auth Modes

- Local mode: set `RBWF_ENABLE_DEMO_AUTH=true` and use `x-demo-role` or `x-user-email`.
- Docker MVP mode: the compose app profile currently enables demo auth for local validation.
- Production mode: set `RBWF_ENABLE_DEMO_AUTH=false`; OIDC/JWT verification must be enabled before accepting user traffic.

### Verification

```bash
backend/.venv/bin/pytest backend/tests
backend/.venv/bin/ruff check backend/app backend/tests backend/migrations
cd backend && .venv/bin/alembic heads
cd frontend && npm run build
docker compose --profile app config
```

## Risks and Decisions

- OIDC provider choice is not fixed yet. Implement provider-neutral JWT/JWKS validation first.
- Production Airflow auth method may differ by deployment. Keep Airflow client auth configurable.
- Policy evaluation must remain explainable. Do not optimize away matched-policy traceability.
- Metrics must avoid leaking tenant-sensitive object keys unless explicitly configured.
