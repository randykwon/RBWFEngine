# Phase 1 API Contract

Base path: `/api`

## Authentication

Temporary MVP header:

```http
x-demo-role: admin
```

## Workflows

```http
GET /workflows
POST /workflows
GET /workflows/{workflow_id}
PUT /workflows/{workflow_id}
POST /workflows/{workflow_id}/publish
POST /workflows/{workflow_id}/run
GET /workflows/{workflow_id}/runs
GET /workflows/runs/{run_id}
POST /workflows/runs/{run_id}/sync
GET /workflows/runs/{run_id}/tasks/{task_id}/logs
```

### Workflow Definition

```json
{
  "nodes": [
    {
      "id": "extract",
      "node_type": "sql",
      "name": "Extract",
      "config": {}
    }
  ],
  "edges": [
    {
      "id": "edge-1",
      "source_node_id": "extract",
      "target_node_id": "notify"
    }
  ]
}
```

## Admin

```http
GET /admin/me
GET /admin/permissions
GET /admin/users
POST /admin/users
GET /admin/teams
POST /admin/teams
GET /admin/departments
POST /admin/departments
GET /admin/roles
POST /admin/roles
POST /admin/role-assignments
GET /admin/object-policies
POST /admin/object-policies
GET /admin/object-policies/evaluate
GET /admin/property-policies
POST /admin/property-policies
GET /admin/property-policies/evaluate
GET /admin/knowledge-policies
POST /admin/knowledge-policies
GET /admin/agent-scopes
POST /admin/agent-scopes
```

### Create User

```json
{
  "email": "builder@example.com",
  "name": "Workflow Builder"
}
```

### Create Role

```json
{
  "name": "workflow-builder",
  "permission_keys": ["workflow.create", "workflow.view"]
}
```

### Assign Role

```json
{
  "subject_type": "user",
  "subject_id": "00000000-0000-0000-0000-000000000000",
  "role_id": "00000000-0000-0000-0000-000000000000"
}
```

### Create Department

```json
{
  "name": "Revenue Operations",
  "parent_department_id": null
}
```

### Create Object Access Policy

```json
{
  "object_type": "table",
  "object_key": "sales.orders",
  "action": "read",
  "effect": "allow",
  "subject_type": "role",
  "subject_id": "00000000-0000-0000-0000-000000000000"
}
```

### Create Property Access Policy

```json
{
  "object_type": "table",
  "object_key": "sales.orders",
  "property_key": "customer_email",
  "visibility": "masked",
  "mask_strategy": "email_partial",
  "subject_type": "role",
  "subject_id": "00000000-0000-0000-0000-000000000000"
}
```

### Create Knowledge Access Policy

```json
{
  "knowledge_type": "folder",
  "knowledge_key": "/sales/playbooks",
  "security_grade": "confidential",
  "action": "read",
  "effect": "allow",
  "subject_type": "role",
  "subject_id": "00000000-0000-0000-0000-000000000000"
}
```

### Create Agent Data Scope

```json
{
  "agent_key": "sales-agent",
  "object_type": "table",
  "object_key": "sales.orders",
  "action": "read",
  "effect": "allow"
}
```

### Evaluate Object Access

```http
GET /admin/object-policies/evaluate?object_type=table&object_key=sales.orders&action=read
```

```json
{
  "object_type": "table",
  "object_key": "sales.orders",
  "action": "read",
  "allowed": true,
  "matched_policy_id": "00000000-0000-0000-0000-000000000000",
  "reason": "explicit_allow"
}
```

### Evaluate Property Access

```http
GET /admin/property-policies/evaluate?object_type=table&object_key=sales.orders&property_key=customer_email
```

```json
{
  "object_type": "table",
  "object_key": "sales.orders",
  "property_key": "customer_email",
  "visibility": "masked",
  "mask_strategy": "email_partial",
  "matched_policy_id": "00000000-0000-0000-0000-000000000000"
}
```

## Audit

```http
GET /audit-logs
```

## Health

```http
GET /health
GET /ready
GET /version
GET /metrics
```

## Error Envelope

All API errors use a consistent envelope and include the request id when available.

```json
{
  "error": {
    "code": "forbidden",
    "message": "Missing permission: workflow.create",
    "request_id": "req-123"
  }
}
```

Clients may set `x-request-id`; otherwise the API generates one and returns it in the response header.
