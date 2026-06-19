from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_admin_can_manage_object_and_property_policies_for_roles() -> None:
    roles_response = client.get("/api/admin/roles")
    assert roles_response.status_code == 200
    viewer_role = next(role for role in roles_response.json() if role["name"] == "viewer")

    object_policy_response = client.post(
        "/api/admin/object-policies",
        json={
            "object_type": "table",
            "object_key": "sales.orders",
            "action": "read",
            "effect": "allow",
            "subject_type": "role",
            "subject_id": viewer_role["id"],
        },
    )
    assert object_policy_response.status_code == 201

    property_policy_response = client.post(
        "/api/admin/property-policies",
        json={
            "object_type": "table",
            "object_key": "sales.orders",
            "property_key": "customer_email",
            "visibility": "masked",
            "mask_strategy": "email_partial",
            "subject_type": "role",
            "subject_id": viewer_role["id"],
        },
    )
    assert property_policy_response.status_code == 201

    object_decision = client.get(
        "/api/admin/object-policies/evaluate",
        headers={"x-demo-role": "viewer"},
        params={"object_type": "table", "object_key": "sales.orders", "action": "read"},
    )
    assert object_decision.status_code == 200
    assert object_decision.json()["allowed"] is True
    assert object_decision.json()["reason"] == "explicit_allow"

    property_decision = client.get(
        "/api/admin/property-policies/evaluate",
        headers={"x-demo-role": "viewer"},
        params={"object_type": "table", "object_key": "sales.orders", "property_key": "customer_email"},
    )
    assert property_decision.status_code == 200
    assert property_decision.json()["visibility"] == "masked"
    assert property_decision.json()["mask_strategy"] == "email_partial"

    audit_response = client.get("/api/audit-logs")
    assert audit_response.status_code == 200
    actions = [event["action"] for event in audit_response.json()]
    assert "policy.object.create" in actions
    assert "policy.property.create" in actions


def test_object_policy_deny_wins_over_allow() -> None:
    user_response = client.post(
        "/api/admin/users",
        json={"email": "analyst@rbwf.local", "name": "Analyst"},
    )
    assert user_response.status_code == 201
    user_id = user_response.json()["id"]

    role_response = client.post(
        "/api/admin/roles",
        json={"name": "data-reader", "permission_keys": ["workflow.view"]},
    )
    assert role_response.status_code == 201
    role_id = role_response.json()["id"]

    assign_response = client.post(
        "/api/admin/role-assignments",
        json={"subject_type": "user", "subject_id": user_id, "role_id": role_id},
    )
    assert assign_response.status_code == 201

    allow_response = client.post(
        "/api/admin/object-policies",
        json={
            "object_type": "table",
            "object_key": "finance.payroll",
            "action": "read",
            "effect": "allow",
            "subject_type": "role",
            "subject_id": role_id,
        },
    )
    assert allow_response.status_code == 201

    deny_response = client.post(
        "/api/admin/object-policies",
        json={
            "object_type": "table",
            "object_key": "finance.payroll",
            "action": "read",
            "effect": "deny",
            "subject_type": "user",
            "subject_id": user_id,
        },
    )
    assert deny_response.status_code == 201

    decision = client.get(
        "/api/admin/object-policies/evaluate",
        headers={"x-user-email": "analyst@rbwf.local"},
        params={"object_type": "table", "object_key": "finance.payroll", "action": "read"},
    )
    assert decision.status_code == 200
    assert decision.json()["allowed"] is False
    assert decision.json()["reason"] == "explicit_deny"


def test_admin_can_create_department_hierarchy() -> None:
    root_response = client.post("/api/admin/departments", json={"name": "Revenue"})
    assert root_response.status_code == 201

    child_response = client.post(
        "/api/admin/departments",
        json={"name": "Sales Operations", "parent_department_id": root_response.json()["id"]},
    )
    assert child_response.status_code == 201
    assert child_response.json()["parent_department_id"] == root_response.json()["id"]

    list_response = client.get("/api/admin/departments")
    assert list_response.status_code == 200
    assert {row["name"] for row in list_response.json()} == {"Revenue", "Sales Operations"}


def test_department_policy_inheritance_allows_child_department_user() -> None:
    user_response = client.post(
        "/api/admin/users",
        json={"email": "revops@rbwf.local", "name": "RevOps Analyst"},
    )
    assert user_response.status_code == 201
    user_id = user_response.json()["id"]

    role_response = client.post(
        "/api/admin/roles",
        json={"name": "workflow-viewer", "permission_keys": ["workflow.view"]},
    )
    assert role_response.status_code == 201
    assign_role_response = client.post(
        "/api/admin/role-assignments",
        json={"subject_type": "user", "subject_id": user_id, "role_id": role_response.json()["id"]},
    )
    assert assign_role_response.status_code == 201

    root = client.post("/api/admin/departments", json={"name": "Revenue"})
    assert root.status_code == 201
    child = client.post(
        "/api/admin/departments",
        json={"name": "Revenue Analytics", "parent_department_id": root.json()["id"]},
    )
    assert child.status_code == 201
    assignment = client.post(
        "/api/admin/department-assignments",
        json={"user_id": user_id, "department_id": child.json()["id"]},
    )
    assert assignment.status_code == 201

    policy = client.post(
        "/api/admin/object-policies",
        json={
            "object_type": "table",
            "object_key": "sales.bookings",
            "action": "read",
            "effect": "allow",
            "subject_type": "department",
            "subject_id": root.json()["id"],
        },
    )
    assert policy.status_code == 201

    decision = client.get(
        "/api/admin/object-policies/evaluate",
        headers={"x-user-email": "revops@rbwf.local"},
        params={"object_type": "table", "object_key": "sales.bookings", "action": "read"},
    )
    assert decision.status_code == 200
    assert decision.json()["allowed"] is True
    assert decision.json()["reason"] == "explicit_allow"


def test_workflow_run_denies_missing_runtime_object_policy() -> None:
    payload = {
        "name": "Restricted Data Flow",
        "definition": {
            "nodes": [
                {
                    "id": "extract",
                    "node_type": "sql",
                    "name": "Extract Payroll",
                    "config": {
                        "object_refs": [
                            {"object_type": "table", "object_key": "finance.payroll", "action": "read"}
                        ]
                    },
                }
            ],
            "edges": [],
        },
    }
    create_response = client.post("/api/workflows", json=payload)
    assert create_response.status_code == 201
    workflow_id = create_response.json()["id"]
    assert client.post(f"/api/workflows/{workflow_id}/publish").status_code == 200

    run_response = client.post(f"/api/workflows/{workflow_id}/run")
    assert run_response.status_code == 403
    assert run_response.json()["error"]["code"] == "forbidden"
    assert "Workflow runtime policy denied" in str(run_response.json()["error"]["message"])


def test_agent_scope_must_allow_agent_node_data_access() -> None:
    admin_role = next(role for role in client.get("/api/admin/roles").json() if role["name"] == "admin")
    object_policy = client.post(
        "/api/admin/object-policies",
        json={
            "object_type": "table",
            "object_key": "sales.orders",
            "action": "read",
            "effect": "allow",
            "subject_type": "role",
            "subject_id": admin_role["id"],
        },
    )
    assert object_policy.status_code == 201

    payload = {
        "name": "Agent Sales Flow",
        "definition": {
            "nodes": [
                {
                    "id": "agent_sales",
                    "node_type": "agent",
                    "name": "Sales Agent",
                    "config": {
                        "agent_key": "sales-agent",
                        "object_refs": [
                            {"object_type": "table", "object_key": "sales.orders", "action": "read"}
                        ],
                    },
                }
            ],
            "edges": [],
        },
    }
    create_response = client.post("/api/workflows", json=payload)
    assert create_response.status_code == 201
    workflow_id = create_response.json()["id"]
    assert client.post(f"/api/workflows/{workflow_id}/publish").status_code == 200

    blocked_run = client.post(f"/api/workflows/{workflow_id}/run")
    assert blocked_run.status_code == 403
    assert "agent_no_matching_scope" in str(blocked_run.json()["error"]["message"])

    scope_response = client.post(
        "/api/admin/agent-scopes",
        json={
            "agent_key": "sales-agent",
            "object_type": "table",
            "object_key": "sales.orders",
            "action": "read",
            "effect": "allow",
        },
    )
    assert scope_response.status_code == 201

    allowed_run = client.post(f"/api/workflows/{workflow_id}/run")
    assert allowed_run.status_code == 200
    assert allowed_run.json()["run"]["status"] == "running"


def test_admin_can_create_knowledge_policy() -> None:
    viewer_role = next(role for role in client.get("/api/admin/roles").json() if role["name"] == "viewer")
    response = client.post(
        "/api/admin/knowledge-policies",
        json={
            "knowledge_type": "folder",
            "knowledge_key": "/sales/playbooks",
            "security_grade": "confidential",
            "action": "read",
            "effect": "allow",
            "subject_type": "role",
            "subject_id": viewer_role["id"],
        },
    )
    assert response.status_code == 201
    assert response.json()["knowledge_key"] == "/sales/playbooks"

    list_response = client.get("/api/admin/knowledge-policies")
    assert list_response.status_code == 200
    assert list_response.json()[0]["security_grade"] == "confidential"
