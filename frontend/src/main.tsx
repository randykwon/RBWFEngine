import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { Activity, FileClock, Play, Plus, Shield, Workflow as WorkflowIcon } from "lucide-react";
import {
  api,
  AgentDataScope,
  AuditEvent,
  Department,
  KnowledgeAccessPolicy,
  ObjectAccessPolicy,
  PropertyAccessPolicy,
  Role,
  TaskLog,
  User,
  Workflow,
  WorkflowEdge,
  WorkflowNode,
  WorkflowRun,
  WorkflowRunSummary
} from "./lib/api";
import "./styles.css";

type View = "workflows" | "builder" | "monitor" | "admin" | "audit";

function App() {
  const [view, setView] = useState<View>("workflows");
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [selected, setSelected] = useState<Workflow | null>(null);
  const [lastRun, setLastRun] = useState<WorkflowRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    setError(null);
    try {
      const rows = await api.listWorkflows();
      setWorkflows(rows);
      if (!selected && rows[0]) setSelected(rows[0]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  const nav = useMemo(
    () => [
      { id: "workflows" as const, label: "Workflows", icon: WorkflowIcon },
      { id: "builder" as const, label: "Builder", icon: Plus },
      { id: "monitor" as const, label: "Monitoring", icon: Activity },
      { id: "admin" as const, label: "Admin", icon: Shield },
      { id: "audit" as const, label: "Audit", icon: FileClock }
    ],
    []
  );

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">RBWFEngine</div>
        {nav.map((item) => {
          const Icon = item.icon;
          return (
            <button
              className={view === item.id ? "nav active" : "nav"}
              key={item.id}
              onClick={() => setView(item.id)}
              title={item.label}
            >
              <Icon size={18} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </aside>
      <main className="main">
        <header className="topbar">
          <div>
            <p className="eyebrow">Production MVP Phase 1</p>
            <h1>{nav.find((item) => item.id === view)?.label}</h1>
          </div>
          <button className="primary" onClick={refresh}>Refresh</button>
        </header>
        {error && <div className="alert">{error}</div>}
        {view === "workflows" && (
          <WorkflowList
            workflows={workflows}
            selected={selected}
            onSelect={setSelected}
            onPublish={async (workflow) => {
              await api.publishWorkflow(workflow.id);
              await refresh();
            }}
            onRun={async (workflow) => {
              const run = await api.runWorkflow(workflow.id);
              setLastRun(run);
              setView("monitor");
            }}
          />
        )}
        {view === "builder" && <Builder onCreated={async () => { await refresh(); setView("workflows"); }} />}
        {view === "monitor" && <Monitoring run={lastRun} selected={selected} onRunUpdated={setLastRun} />}
        {view === "admin" && <AdminPanel />}
        {view === "audit" && <AuditPanel />}
      </main>
    </div>
  );
}

function WorkflowList({
  workflows,
  selected,
  onSelect,
  onPublish,
  onRun
}: {
  workflows: Workflow[];
  selected: Workflow | null;
  onSelect: (workflow: Workflow) => void;
  onPublish: (workflow: Workflow) => void;
  onRun: (workflow: Workflow) => void;
}) {
  return (
    <section className="panel">
      <div className="table">
        <div className="row head">
          <span>Name</span>
          <span>Status</span>
          <span>Version</span>
          <span>Nodes</span>
          <span>Actions</span>
        </div>
        {workflows.map((workflow) => (
          <div className={selected?.id === workflow.id ? "row selected" : "row"} key={workflow.id}>
            <button className="link" onClick={() => onSelect(workflow)}>{workflow.name}</button>
            <span className={`badge ${workflow.status}`}>{workflow.status}</span>
            <span>v{workflow.latest_version}</span>
            <span>{workflow.node_count} / {workflow.edge_count}</span>
            <span className="actions">
              <button onClick={() => onPublish(workflow)}>Publish</button>
              <button className="iconButton" onClick={() => onRun(workflow)} title="Run workflow">
                <Play size={16} />
              </button>
            </span>
          </div>
        ))}
        {workflows.length === 0 && <div className="empty">Create your first workflow in Builder.</div>}
      </div>
    </section>
  );
}

function Builder({ onCreated }: { onCreated: () => void }) {
  const [name, setName] = useState("Daily Sales Refresh");
  const [description, setDescription] = useState("Extract sales data and notify the operations team.");
  const [nodes, setNodes] = useState<WorkflowNode[]>([
    { id: "extract", node_type: "sql", name: "Extract Sales", config: { sql: "select * from sales.orders" } },
    { id: "transform", node_type: "python", name: "Transform Metrics", config: {} },
    { id: "notify", node_type: "notification", name: "Notify Team", config: { channel: "#ops" } }
  ]);
  const [edges, setEdges] = useState<WorkflowEdge[]>([
    { id: "edge-1", source_node_id: "extract", target_node_id: "transform" },
    { id: "edge-2", source_node_id: "transform", target_node_id: "notify" }
  ]);
  const [selectedNodeId, setSelectedNodeId] = useState("extract");

  const validation = validateDefinition(nodes, edges);
  const selectedNode = nodes.find((node) => node.id === selectedNodeId) ?? nodes[0];

  async function createSample() {
    if (validation.length > 0) return;
    await api.createWorkflow({
      name,
      description,
      definition: { nodes, edges }
    });
    onCreated();
  }

  function addNode() {
    const index = nodes.length + 1;
    const id = `task_${index}`;
    setNodes([...nodes, { id, node_type: "python", name: `Task ${index}`, config: {} }]);
    if (nodes.length > 0) {
      setEdges([...edges, { id: `edge-${Date.now()}`, source_node_id: nodes[nodes.length - 1].id, target_node_id: id }]);
    }
    setSelectedNodeId(id);
  }

  function updateSelectedNode(update: Partial<WorkflowNode>) {
    setNodes(nodes.map((node) => (node.id === selectedNode?.id ? { ...node, ...update } : node)));
  }

  function updateConfig(raw: string) {
    try {
      const config = raw.trim() ? JSON.parse(raw) : {};
      updateSelectedNode({ config });
    } catch {
      updateSelectedNode({ config: { parse_error: raw } });
    }
  }

  return (
    <section className="builder">
      <div className="formPanel">
        <label>Name<input value={name} onChange={(event) => setName(event.target.value)} /></label>
        <label>Description<textarea value={description} onChange={(event) => setDescription(event.target.value)} /></label>
        <div className="actions">
          <button className="primary" onClick={createSample} disabled={validation.length > 0}>Create Workflow</button>
          <button onClick={addNode}>Add Node</button>
        </div>
        {validation.length > 0 && (
          <div className="alert compact">
            {validation.map((item) => <div key={item}>{item}</div>)}
          </div>
        )}
        {selectedNode && (
          <div className="nodeEditor">
            <label>Node name<input value={selectedNode.name} onChange={(event) => updateSelectedNode({ name: event.target.value })} /></label>
            <label>Type
              <select value={selectedNode.node_type} onChange={(event) => updateSelectedNode({ node_type: event.target.value })}>
                <option value="sql">SQL</option>
                <option value="python">Python</option>
                <option value="http">HTTP</option>
                <option value="notification">Notification</option>
                <option value="agent">Agent</option>
              </select>
            </label>
            <label>Config JSON
              <textarea
                value={JSON.stringify(selectedNode.config ?? {}, null, 2)}
                onChange={(event) => updateConfig(event.target.value)}
              />
            </label>
          </div>
        )}
      </div>
      <div className="canvas">
        {nodes.map((node, index) => (
          <React.Fragment key={node.id}>
            <button
              className={selectedNode?.id === node.id ? "node activeNode" : "node"}
              onClick={() => setSelectedNodeId(node.id)}
            >
              <span>{node.name}</span>
              <small>{node.node_type}</small>
            </button>
            {index < nodes.length - 1 && <div className="edgeLine" />}
          </React.Fragment>
        ))}
      </div>
    </section>
  );
}

function Monitoring({
  run,
  selected,
  onRunUpdated
}: {
  run: WorkflowRun | null;
  selected: Workflow | null;
  onRunUpdated: (run: WorkflowRun) => void;
}) {
  const [runs, setRuns] = useState<WorkflowRunSummary[]>([]);
  const [log, setLog] = useState<TaskLog | null>(null);

  async function refreshRuns() {
    if (!selected) return;
    setRuns(await api.listWorkflowRuns(selected.id));
  }

  async function syncRun() {
    if (!run) return;
    const next = await api.syncWorkflowRun(run.run.id);
    onRunUpdated(next);
    await refreshRuns();
  }

  async function loadLog(taskId: string) {
    if (!run) return;
    setLog(await api.getTaskLog(run.run.id, taskId));
  }

  useEffect(() => {
    refreshRuns();
  }, [selected?.id]);

  return (
    <section className="monitorGrid">
      <div className="panel">
        <div className="panelHeader">
          <h2>Runs</h2>
          <button onClick={refreshRuns}>Refresh</button>
        </div>
        <div className="table compactRows">
          {runs.map((row) => (
            <div className="runRow" key={row.id}>
              <span>{new Date(row.started_at).toLocaleString()}</span>
              <span className={`badge ${row.status}`}>{row.status}</span>
            </div>
          ))}
          {runs.length === 0 && <div className="empty">No runs for the selected workflow.</div>}
        </div>
      </div>
      <div className="panel">
      {!run ? (
        <div className="empty">{selected ? "Run the selected workflow to see task status." : "No run selected."}</div>
      ) : (
        <>
          <div className="panelHeader">
            <h2>Selected Run</h2>
            <button onClick={syncRun}>Sync</button>
          </div>
          <div className="summary">
            <div><span>Run ID</span><strong>{run.run.id}</strong></div>
            <div><span>Status</span><strong>{run.run.status}</strong></div>
            <div><span>DAG</span><strong>{run.run.airflow_dag_id}</strong></div>
          </div>
          <div className="table">
            {run.tasks.map((task) => (
              <div className="row" key={task.task_id}>
                <span>{task.task_id}</span>
                <span className="badge running">{task.state}</span>
                <span>{task.duration ?? "-"}s</span>
                <span><button onClick={() => loadLog(task.task_id)}>Log</button></span>
              </div>
            ))}
          </div>
          {log && <pre className="logView">{log.content}</pre>}
        </>
      )}
      </div>
    </section>
  );
}

function validateDefinition(nodes: WorkflowNode[], edges: WorkflowEdge[]) {
  const errors: string[] = [];
  const ids = new Set(nodes.map((node) => node.id));
  if (nodes.length === 0) errors.push("At least one node is required.");
  for (const node of nodes) {
    if (!node.id.trim()) errors.push("Every node needs an id.");
    if (!node.name.trim()) errors.push(`Node ${node.id} needs a name.`);
    if ((node.config as Record<string, unknown>)?.parse_error) errors.push(`Node ${node.id} has invalid JSON config.`);
  }
  for (const edge of edges) {
    if (!ids.has(edge.source_node_id) || !ids.has(edge.target_node_id)) {
      errors.push(`Edge ${edge.id} references an unknown node.`);
    }
  }
  return errors;
}

function AdminPanel() {
  const [permissions, setPermissions] = useState<Array<{ key: string; category: string }>>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [objectPolicies, setObjectPolicies] = useState<ObjectAccessPolicy[]>([]);
  const [propertyPolicies, setPropertyPolicies] = useState<PropertyAccessPolicy[]>([]);
  const [knowledgePolicies, setKnowledgePolicies] = useState<KnowledgeAccessPolicy[]>([]);
  const [agentScopes, setAgentScopes] = useState<AgentDataScope[]>([]);
  const [email, setEmail] = useState("builder@example.com");
  const [roleName, setRoleName] = useState("workflow-builder");
  const [departmentName, setDepartmentName] = useState("Revenue Operations");
  const [objectKey, setObjectKey] = useState("sales.orders");
  const [propertyKey, setPropertyKey] = useState("customer_email");
  const [knowledgeKey, setKnowledgeKey] = useState("/sales/playbooks");
  const [agentKey, setAgentKey] = useState("sales-agent");

  async function refreshAdmin() {
    const [
      permissionRows,
      userRows,
      roleRows,
      departmentRows,
      objectPolicyRows,
      propertyPolicyRows,
      knowledgePolicyRows,
      agentScopeRows
    ] = await Promise.all([
      api.listPermissions(),
      api.listUsers(),
      api.listRoles(),
      api.listDepartments(),
      api.listObjectPolicies(),
      api.listPropertyPolicies(),
      api.listKnowledgePolicies(),
      api.listAgentScopes()
    ]);
    setPermissions(permissionRows);
    setUsers(userRows);
    setRoles(roleRows);
    setDepartments(departmentRows);
    setObjectPolicies(objectPolicyRows);
    setPropertyPolicies(propertyPolicyRows);
    setKnowledgePolicies(knowledgePolicyRows);
    setAgentScopes(agentScopeRows);
  }

  useEffect(() => {
    refreshAdmin();
  }, []);

  async function createBuilderUser() {
    await api.createUser({ email, name: "Workflow Builder" });
    await refreshAdmin();
  }

  async function createBuilderRole() {
    await api.createRole({
      name: roleName,
      permission_keys: ["workflow.create", "workflow.view", "workflow.edit"]
    });
    await refreshAdmin();
  }

  async function assignFirstRole() {
    const targetUser = users.find((row) => row.email === email) ?? users[0];
    const targetRole = roles.find((row) => row.name === roleName) ?? roles[0];
    if (!targetUser || !targetRole) return;
    await api.assignRole({ subject_type: "user", subject_id: targetUser.id, role_id: targetRole.id });
    await refreshAdmin();
  }

  async function createDepartment() {
    await api.createDepartment({ name: departmentName });
    await refreshAdmin();
  }

  async function createRoleObjectPolicy(effect: "allow" | "deny") {
    const targetRole = roles.find((row) => row.name === roleName) ?? roles[0];
    if (!targetRole) return;
    await api.createObjectPolicy({
      object_type: "table",
      object_key: objectKey,
      action: "read",
      effect,
      subject_type: "role",
      subject_id: targetRole.id
    });
    await refreshAdmin();
  }

  async function createRolePropertyPolicy(visibility: "visible" | "masked" | "hidden") {
    const targetRole = roles.find((row) => row.name === roleName) ?? roles[0];
    if (!targetRole) return;
    await api.createPropertyPolicy({
      object_type: "table",
      object_key: objectKey,
      property_key: propertyKey,
      visibility,
      mask_strategy: visibility === "masked" ? "email_partial" : null,
      subject_type: "role",
      subject_id: targetRole.id
    });
    await refreshAdmin();
  }

  async function createRoleKnowledgePolicy() {
    const targetRole = roles.find((row) => row.name === roleName) ?? roles[0];
    if (!targetRole) return;
    await api.createKnowledgePolicy({
      knowledge_type: "folder",
      knowledge_key: knowledgeKey,
      security_grade: "confidential",
      action: "read",
      effect: "allow",
      subject_type: "role",
      subject_id: targetRole.id
    });
    await refreshAdmin();
  }

  async function createAgentScope(effect: "allow" | "deny") {
    await api.createAgentScope({
      agent_key: agentKey,
      object_type: "table",
      object_key: objectKey,
      action: "read",
      effect
    });
    await refreshAdmin();
  }

  return (
    <section className="adminGrid">
      <div className="panel adminColumn">
        <h2>Users</h2>
        <label>Email<input value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        <button className="primary" onClick={createBuilderUser}>Create User</button>
        {users.map((row) => (
          <div className="permission" key={row.id}>
            <span>{row.status}</span>
            <strong>{row.email}</strong>
          </div>
        ))}
      </div>
      <div className="panel adminColumn">
        <h2>Roles</h2>
        <label>Role<input value={roleName} onChange={(event) => setRoleName(event.target.value)} /></label>
        <div className="actions">
          <button className="primary" onClick={createBuilderRole}>Create Role</button>
          <button onClick={assignFirstRole}>Assign</button>
        </div>
        {roles.map((row) => (
          <div className="permission" key={row.id}>
            <span>{row.permissions.length} permissions</span>
            <strong>{row.name}</strong>
          </div>
        ))}
      </div>
      <div className="panel adminColumn">
        <h2>Permissions</h2>
        {permissions.map((permission) => (
          <div className="permission" key={permission.key}>
            <span>{permission.category}</span>
            <strong>{permission.key}</strong>
          </div>
        ))}
      </div>
      <div className="panel adminColumn">
        <h2>Departments</h2>
        <label>Department<input value={departmentName} onChange={(event) => setDepartmentName(event.target.value)} /></label>
        <button className="primary" onClick={createDepartment}>Create Department</button>
        {departments.map((row) => (
          <div className="permission" key={row.id}>
            <span>{row.parent_department_id ? "child" : "root"}</span>
            <strong>{row.name}</strong>
          </div>
        ))}
      </div>
      <div className="panel adminColumn">
        <h2>Object Policies</h2>
        <label>Object key<input value={objectKey} onChange={(event) => setObjectKey(event.target.value)} /></label>
        <div className="actions">
          <button className="primary" onClick={() => createRoleObjectPolicy("allow")}>Allow Read</button>
          <button onClick={() => createRoleObjectPolicy("deny")}>Deny Read</button>
        </div>
        {objectPolicies.map((row) => (
          <div className="permission" key={row.id}>
            <span>{row.effect} {row.action}</span>
            <strong>{row.object_key}</strong>
          </div>
        ))}
      </div>
      <div className="panel adminColumn">
        <h2>Property Policies</h2>
        <label>Property<input value={propertyKey} onChange={(event) => setPropertyKey(event.target.value)} /></label>
        <div className="actions">
          <button className="primary" onClick={() => createRolePropertyPolicy("masked")}>Mask</button>
          <button onClick={() => createRolePropertyPolicy("hidden")}>Hide</button>
        </div>
        {propertyPolicies.map((row) => (
          <div className="permission" key={row.id}>
            <span>{row.visibility}</span>
            <strong>{row.object_key}.{row.property_key}</strong>
          </div>
        ))}
      </div>
      <div className="panel adminColumn">
        <h2>Knowledge Policies</h2>
        <label>Knowledge key<input value={knowledgeKey} onChange={(event) => setKnowledgeKey(event.target.value)} /></label>
        <button className="primary" onClick={createRoleKnowledgePolicy}>Allow Folder</button>
        {knowledgePolicies.map((row) => (
          <div className="permission" key={row.id}>
            <span>{row.security_grade} {row.effect}</span>
            <strong>{row.knowledge_key}</strong>
          </div>
        ))}
      </div>
      <div className="panel adminColumn">
        <h2>Agent Scopes</h2>
        <label>Agent key<input value={agentKey} onChange={(event) => setAgentKey(event.target.value)} /></label>
        <div className="actions">
          <button className="primary" onClick={() => createAgentScope("allow")}>Allow Read</button>
          <button onClick={() => createAgentScope("deny")}>Deny Read</button>
        </div>
        {agentScopes.map((row) => (
          <div className="permission" key={row.id}>
            <span>{row.agent_key} {row.effect}</span>
            <strong>{row.object_key}</strong>
          </div>
        ))}
      </div>
    </section>
  );
}

function AuditPanel() {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  useEffect(() => {
    api.listAuditLogs().then(setEvents);
  }, []);
  return (
    <section className="panel">
      <div className="table">
        {events.map((event) => (
          <div className="row" key={event.id}>
            <span>{event.action}</span>
            <span>{event.resource_type}</span>
            <span>{event.resource_id.slice(0, 8)}</span>
            <span>{new Date(event.created_at).toLocaleString()}</span>
          </div>
        ))}
        {events.length === 0 && <div className="empty">No audit events yet.</div>}
      </div>
    </section>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
