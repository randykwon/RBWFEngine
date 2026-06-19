# Phase 1 Architecture

```mermaid
flowchart TB
    subgraph Frontend
        App["React Console"]
        Builder["Workflow Builder"]
        Monitor["Run Monitoring"]
        Admin["Admin MVP"]
    end

    subgraph Backend
        API["FastAPI"]
        RBAC["Permission Guard"]
        AdminSvc["RBAC Admin Service"]
        WorkflowSvc["Workflow Service"]
        Compiler["DAG Compiler"]
        Deploy["DAG Deployment Service"]
        AirflowClient["Airflow Client Boundary"]
        Audit["Audit Logger"]
    end

    subgraph Storage
        SQLite["SQLite Local Dev"]
        Postgres["PostgreSQL Production Target"]
        Redis["Redis Phase 1 Cache Target"]
    end

    subgraph Runtime
        Airflow["Airflow Cluster"]
        DAGRepo["DAG Repository"]
    end

    App --> API
    Builder --> API
    Monitor --> API
    Admin --> API
    API --> RBAC
    API --> AdminSvc
    API --> WorkflowSvc
    RBAC --> AdminSvc
    WorkflowSvc --> Compiler
    Compiler --> Deploy
    Deploy --> DAGRepo
    WorkflowSvc --> AirflowClient
    WorkflowSvc --> Audit
    WorkflowSvc --> SQLite
    WorkflowSvc --> Postgres
    AirflowClient -. REST .-> Airflow
    DAGRepo --> Airflow
```

The current scaffold intentionally isolates persistence and Airflow calls behind service boundaries. That lets backend/frontend development proceed immediately while PostgreSQL, Alembic, and the real Airflow deployment path are added next.
