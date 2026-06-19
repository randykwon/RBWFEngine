from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app

client = TestClient(app)


def test_workflow_create_publish_and_run() -> None:
    payload = {
        "name": "Daily Sales Refresh",
        "definition": {
            "nodes": [
                {"id": "extract", "node_type": "sql", "name": "Extract"},
                {"id": "notify", "node_type": "notification", "name": "Notify"},
            ],
            "edges": [{"id": "e1", "source_node_id": "extract", "target_node_id": "notify"}],
        },
    }

    create_response = client.post("/api/workflows", json=payload)
    assert create_response.status_code == 201
    workflow_id = create_response.json()["id"]

    publish_response = client.post(f"/api/workflows/{workflow_id}/publish")
    assert publish_response.status_code == 200
    assert publish_response.json()["status"] == "published"
    dag_id = publish_response.json()["dag_id"]
    assert dag_id
    dag_file = Path(get_settings().dag_repository_path) / f"{dag_id}.py"
    assert dag_file.exists()
    dag_source = dag_file.read_text(encoding="utf-8")
    assert f'dag_id="{dag_id}"' in dag_source
    assert "task_extract >> task_notify" in dag_source

    run_response = client.post(f"/api/workflows/{workflow_id}/run")
    assert run_response.status_code == 200
    assert run_response.json()["run"]["status"] == "running"
    assert len(run_response.json()["tasks"]) == 2

    run_id = run_response.json()["run"]["id"]
    runs_response = client.get(f"/api/workflows/{workflow_id}/runs")
    assert runs_response.status_code == 200
    assert runs_response.json()[0]["id"] == run_id

    monitor_response = client.get(f"/api/workflows/runs/{run_id}")
    assert monitor_response.status_code == 200
    assert monitor_response.json()["run"]["id"] == run_id

    sync_response = client.post(f"/api/workflows/runs/{run_id}/sync")
    assert sync_response.status_code == 200
    assert sync_response.json()["run"]["id"] == run_id

    log_response = client.get(f"/api/workflows/runs/{run_id}/tasks/execute_workflow_nodes/logs")
    assert log_response.status_code == 200
    assert "Task log is available" in log_response.json()["content"]

    audit_response = client.get("/api/audit-logs")
    assert audit_response.status_code == 200
    actions = [event["action"] for event in audit_response.json()]
    assert "workflow.create" in actions
    assert "workflow.publish" in actions
    assert "workflow.run" in actions


def test_viewer_cannot_create_workflow() -> None:
    response = client.post(
        "/api/workflows",
        headers={"x-demo-role": "viewer"},
        json={"name": "Forbidden Workflow"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_request_id_is_returned_on_success_and_error() -> None:
    success = client.get("/api/workflows", headers={"x-request-id": "req-test-1"})
    assert success.status_code == 200
    assert success.headers["x-request-id"] == "req-test-1"

    error = client.post(
        "/api/workflows",
        headers={"x-demo-role": "viewer", "x-request-id": "req-test-2"},
        json={"name": "Forbidden Workflow"},
    )
    assert error.status_code == 403
    assert error.headers["x-request-id"] == "req-test-2"
    assert error.json()["error"]["request_id"] == "req-test-2"
