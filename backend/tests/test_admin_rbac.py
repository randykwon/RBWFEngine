from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_admin_can_create_user_role_and_assign_permissions() -> None:
    user_response = client.post(
        "/api/admin/users",
        json={"email": "builder@rbwf.local", "name": "Workflow Builder"},
    )
    assert user_response.status_code == 201
    user_id = user_response.json()["id"]

    role_response = client.post(
        "/api/admin/roles",
        json={
            "name": "workflow-builder",
            "permission_keys": ["workflow.create", "workflow.view"],
        },
    )
    assert role_response.status_code == 201
    assert role_response.json()["permissions"] == ["workflow.create", "workflow.view"]
    role_id = role_response.json()["id"]

    assign_response = client.post(
        "/api/admin/role-assignments",
        json={"subject_type": "user", "subject_id": user_id, "role_id": role_id},
    )
    assert assign_response.status_code == 201

    create_response = client.post(
        "/api/workflows",
        headers={"x-user-email": "builder@rbwf.local"},
        json={"name": "Builder Owned Workflow"},
    )
    assert create_response.status_code == 201


def test_operator_cannot_manage_roles() -> None:
    response = client.get("/api/admin/roles", headers={"x-demo-role": "operator"})
    assert response.status_code == 403
