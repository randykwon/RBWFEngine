from __future__ import annotations

from typing import Any
from uuid import uuid4

import requests
from fastapi import HTTPException, status

from app.core.config import get_settings


class AirflowClient:
    """Boundary for Airflow REST API calls with a mock fallback for local MVP work."""

    def trigger_dag(self, dag_id: str, conf: dict[str, Any]) -> str:
        if not get_settings().airflow_use_mock:
            response = self._request(
                "POST",
                f"/api/v1/dags/{dag_id}/dagRuns",
                json={"conf": conf},
            )
            return response["dag_run_id"]
        return f"manual__{dag_id}__{uuid4()}"

    def get_dag_run(self, dag_id: str, dag_run_id: str) -> dict[str, Any]:
        if not get_settings().airflow_use_mock:
            return self._request("GET", f"/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}")
        return {"dag_id": dag_id, "dag_run_id": dag_run_id, "state": "running"}

    def get_task_instances(self, dag_id: str, dag_run_id: str) -> list[dict[str, Any]]:
        if not get_settings().airflow_use_mock:
            response = self._request("GET", f"/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances")
            return response.get("task_instances", [])
        return [
            {
                "task_id": "validate_runtime_permissions",
                "state": "success",
                "duration": 1.2,
                "dag_id": dag_id,
                "dag_run_id": dag_run_id,
            },
            {
                "task_id": "execute_workflow_nodes",
                "state": "running",
                "duration": None,
                "dag_id": dag_id,
                "dag_run_id": dag_run_id,
            },
        ]

    def get_task_log(
        self,
        dag_id: str,
        dag_run_id: str,
        task_id: str,
        try_number: int = 1,
    ) -> str:
        if not get_settings().airflow_use_mock:
            settings = get_settings()
            url = (
                f"{settings.airflow_base_url.rstrip('/')}/api/v1/dags/{dag_id}"
                f"/dagRuns/{dag_run_id}/taskInstances/{task_id}/logs/{try_number}"
            )
            response = requests.get(
                url,
                auth=(settings.airflow_username, settings.airflow_password),
                timeout=15,
            )
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Airflow log request failed: {response.status_code}",
                )
            return response.text
        return f"[mock] {dag_id}/{dag_run_id}/{task_id} try={try_number}\nTask log is available."

    def _request(self, method: str, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        settings = get_settings()
        url = f"{settings.airflow_base_url.rstrip('/')}{path}"
        response = requests.request(
            method,
            url,
            json=json,
            auth=(settings.airflow_username, settings.airflow_password),
            timeout=15,
        )
        if response.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Airflow request failed: {response.status_code}",
            )
        return response.json()


airflow_client = AirflowClient()
