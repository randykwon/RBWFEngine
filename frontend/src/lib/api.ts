export type WorkflowNode = {
  id: string;
  node_type: string;
  name: string;
  config?: Record<string, unknown>;
};

export type WorkflowEdge = {
  id: string;
  source_node_id: string;
  target_node_id: string;
};

export type WorkflowDefinition = {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
};

export type Workflow = {
  id: string;
  name: string;
  description?: string;
  status: "draft" | "published" | "archived";
  latest_version: number;
  node_count: number;
  edge_count: number;
  definition?: WorkflowDefinition;
  dag_id?: string;
};

export type WorkflowRun = {
  run: {
    id: string;
    workflow_id: string;
    airflow_dag_id: string;
    airflow_dag_run_id: string;
    status: string;
    started_at: string;
  };
  tasks: Array<{ task_id: string; state: string; duration: number | null }>;
};

export type WorkflowRunSummary = {
  id: string;
  workflow_id: string;
  workflow_version_id: string;
  airflow_dag_id: string;
  airflow_dag_run_id: string;
  status: string;
  started_at: string;
  ended_at?: string | null;
};

export type TaskLog = {
  run_id: string;
  task_id: string;
  try_number: number;
  content: string;
};

export type AuditEvent = {
  id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  created_at: string;
};

export type User = {
  id: string;
  email: string;
  name: string;
  status: string;
};

export type Role = {
  id: string;
  name: string;
  description?: string;
  permissions: string[];
};

export type Department = {
  id: string;
  name: string;
  parent_department_id?: string | null;
};

export type ObjectAccessPolicy = {
  id: string;
  object_type: string;
  object_key: string;
  action: string;
  effect: string;
  subject_type: string;
  subject_id: string;
};

export type PropertyAccessPolicy = {
  id: string;
  object_type: string;
  object_key: string;
  property_key: string;
  visibility: string;
  mask_strategy?: string | null;
  subject_type: string;
  subject_id: string;
};

export type KnowledgeAccessPolicy = {
  id: string;
  knowledge_type: string;
  knowledge_key: string;
  security_grade: string;
  action: string;
  effect: string;
  subject_type: string;
  subject_id: string;
};

export type AgentDataScope = {
  id: string;
  agent_key: string;
  object_type: string;
  object_key: string;
  action: string;
  effect: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "x-demo-role": "admin",
      ...(init?.headers ?? {})
    }
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error?.message ?? body.detail ?? `Request failed: ${response.status}`);
  }
  return response.json();
}

export const api = {
  listWorkflows: () => request<Workflow[]>("/api/workflows"),
  createWorkflow: (body: { name: string; description?: string; definition: WorkflowDefinition }) =>
    request<Workflow>("/api/workflows", { method: "POST", body: JSON.stringify(body) }),
  getWorkflow: (id: string) => request<Workflow>(`/api/workflows/${id}`),
  publishWorkflow: (id: string) => request<Workflow>(`/api/workflows/${id}/publish`, { method: "POST" }),
  runWorkflow: (id: string) => request<WorkflowRun>(`/api/workflows/${id}/run`, { method: "POST" }),
  listWorkflowRuns: (id: string) => request<WorkflowRunSummary[]>(`/api/workflows/${id}/runs`),
  syncWorkflowRun: (id: string) =>
    request<WorkflowRun>(`/api/workflows/runs/${id}/sync`, { method: "POST" }),
  getTaskLog: (runId: string, taskId: string) =>
    request<TaskLog>(`/api/workflows/runs/${runId}/tasks/${taskId}/logs`),
  listAuditLogs: () => request<AuditEvent[]>("/api/audit-logs"),
  listPermissions: () => request<Array<{ id: string; key: string; category: string }>>("/api/admin/permissions"),
  listUsers: () => request<User[]>("/api/admin/users"),
  createUser: (body: { email: string; name: string }) =>
    request<User>("/api/admin/users", { method: "POST", body: JSON.stringify(body) }),
  listDepartments: () => request<Department[]>("/api/admin/departments"),
  createDepartment: (body: { name: string; parent_department_id?: string | null }) =>
    request<Department>("/api/admin/departments", { method: "POST", body: JSON.stringify(body) }),
  listRoles: () => request<Role[]>("/api/admin/roles"),
  createRole: (body: { name: string; description?: string; permission_keys: string[] }) =>
    request<Role>("/api/admin/roles", { method: "POST", body: JSON.stringify(body) }),
  assignRole: (body: { subject_type: "user" | "team"; subject_id: string; role_id: string }) =>
    request<{ id: string; status: string }>("/api/admin/role-assignments", {
      method: "POST",
      body: JSON.stringify(body)
    }),
  listObjectPolicies: () => request<ObjectAccessPolicy[]>("/api/admin/object-policies"),
  createObjectPolicy: (body: {
    object_type: string;
    object_key: string;
    action: string;
    effect: string;
    subject_type: string;
    subject_id: string;
  }) => request<ObjectAccessPolicy>("/api/admin/object-policies", { method: "POST", body: JSON.stringify(body) }),
  listPropertyPolicies: () => request<PropertyAccessPolicy[]>("/api/admin/property-policies"),
  createPropertyPolicy: (body: {
    object_type: string;
    object_key: string;
    property_key: string;
    visibility: string;
    mask_strategy?: string | null;
    subject_type: string;
    subject_id: string;
  }) => request<PropertyAccessPolicy>("/api/admin/property-policies", { method: "POST", body: JSON.stringify(body) }),
  listKnowledgePolicies: () => request<KnowledgeAccessPolicy[]>("/api/admin/knowledge-policies"),
  createKnowledgePolicy: (body: {
    knowledge_type: string;
    knowledge_key: string;
    security_grade: string;
    action: string;
    effect: string;
    subject_type: string;
    subject_id: string;
  }) => request<KnowledgeAccessPolicy>("/api/admin/knowledge-policies", { method: "POST", body: JSON.stringify(body) }),
  listAgentScopes: () => request<AgentDataScope[]>("/api/admin/agent-scopes"),
  createAgentScope: (body: {
    agent_key: string;
    object_type: string;
    object_key: string;
    action: string;
    effect: string;
  }) => request<AgentDataScope>("/api/admin/agent-scopes", { method: "POST", body: JSON.stringify(body) })
};
