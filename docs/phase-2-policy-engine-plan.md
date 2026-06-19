# Phase 2 Policy Engine Plan

## Goal

Deepen RBWFEngine authorization from coarse feature permissions into data-aware policies that can govern objects, properties, departments, and future agent runtime scopes.

## Implemented in This Step

- Department hierarchy model and Admin API.
- User-to-department assignment API.
- Object access policy model for table/document/API-style resources.
- Property access policy model for column/field visibility and masking.
- Knowledge access policy model for document/folder/security-grade governance.
- Agent data scope model for constraining agent node data access.
- Policy evaluation service with deny-overrides-allow behavior.
- Runtime workflow policy enforcement before Airflow DAG trigger.
- Admin API endpoints to create, list, and evaluate object/property policies.
- Admin API endpoints to create and list knowledge policies and agent scopes.
- Audit events for department and policy creation.
- Admin console sections for departments, object policies, and property policies.
- Admin console sections for knowledge policies and agent scopes.
- Tests covering allow, deny precedence, masking, department hierarchy, inherited department policy, agent scope enforcement, runtime workflow denial, and audit capture.

## Current Policy Semantics

- Object policies are scoped by tenant, object type, object key, action, subject type, and subject id.
- Property policies are scoped by tenant, object type, object key, property key, subject type, and subject id.
- Object access defaults to deny when no policy matches.
- Property visibility defaults to hidden when no policy matches.
- Explicit deny wins over explicit allow for object access.
- Hidden wins over masked, and masked wins over visible for property access.
- Department policies are inherited by users assigned to child departments.
- Agent nodes must pass both user object policy and agent data scope checks.

## Remaining Work

- Add organization units above departments.
- Add knowledge policy evaluation and runtime retrieval enforcement.
- Add policy update/delete APIs with before/after audit records.
- Add policy search, filters, pagination, and bulk import/export.
- Replace demo headers with OIDC/JWT identity and tenant resolution.

## Phase 3 Started

- Readiness checks now validate database connectivity.
- Metrics endpoint exposes core operational counters for workflows, runs, and audit events.
- Next Phase 3 work should add structured logs, OpenTelemetry traces, Prometheus exposition, CI image publishing, and production deployment manifests.
