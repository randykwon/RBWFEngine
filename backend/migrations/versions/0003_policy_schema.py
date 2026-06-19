"""policy schema

Revision ID: 0003_policy_schema
Revises: 0002_rbac_schema
Create Date: 2026-06-19
"""

from alembic import op
import sqlalchemy as sa

from app.models.orm import GUID

revision = "0003_policy_schema"
down_revision = "0002_rbac_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "departments",
        sa.Column("id", GUID(), primary_key=True),
        sa.Column("tenant_id", GUID(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("parent_department_id", GUID(), sa.ForeignKey("departments.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "name", name="uq_departments_tenant_name"),
    )
    op.create_index("ix_departments_tenant_id", "departments", ["tenant_id"])
    op.create_index("ix_departments_parent_department_id", "departments", ["parent_department_id"])

    op.create_table(
        "object_access_policies",
        sa.Column("id", GUID(), primary_key=True),
        sa.Column("tenant_id", GUID(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("object_type", sa.String(length=80), nullable=False),
        sa.Column("object_key", sa.String(length=512), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("effect", sa.String(length=16), nullable=False),
        sa.Column("subject_type", sa.String(length=32), nullable=False),
        sa.Column("subject_id", GUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id",
            "object_type",
            "object_key",
            "action",
            "subject_type",
            "subject_id",
            name="uq_object_policy_scope",
        ),
    )
    op.create_index("ix_object_access_policies_tenant_id", "object_access_policies", ["tenant_id"])
    op.create_index("ix_object_access_policies_subject_id", "object_access_policies", ["subject_id"])

    op.create_table(
        "user_departments",
        sa.Column("id", GUID(), primary_key=True),
        sa.Column("user_id", GUID(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("department_id", GUID(), sa.ForeignKey("departments.id"), nullable=False),
        sa.UniqueConstraint("user_id", "department_id", name="uq_user_departments_user_department"),
    )
    op.create_index("ix_user_departments_user_id", "user_departments", ["user_id"])
    op.create_index("ix_user_departments_department_id", "user_departments", ["department_id"])

    op.create_table(
        "property_access_policies",
        sa.Column("id", GUID(), primary_key=True),
        sa.Column("tenant_id", GUID(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("object_type", sa.String(length=80), nullable=False),
        sa.Column("object_key", sa.String(length=512), nullable=False),
        sa.Column("property_key", sa.String(length=160), nullable=False),
        sa.Column("visibility", sa.String(length=32), nullable=False),
        sa.Column("mask_strategy", sa.String(length=80)),
        sa.Column("subject_type", sa.String(length=32), nullable=False),
        sa.Column("subject_id", GUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id",
            "object_type",
            "object_key",
            "property_key",
            "subject_type",
            "subject_id",
            name="uq_property_policy_scope",
        ),
    )
    op.create_index("ix_property_access_policies_tenant_id", "property_access_policies", ["tenant_id"])
    op.create_index("ix_property_access_policies_subject_id", "property_access_policies", ["subject_id"])

    op.create_table(
        "knowledge_access_policies",
        sa.Column("id", GUID(), primary_key=True),
        sa.Column("tenant_id", GUID(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("knowledge_type", sa.String(length=80), nullable=False),
        sa.Column("knowledge_key", sa.String(length=512), nullable=False),
        sa.Column("security_grade", sa.String(length=80), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("effect", sa.String(length=16), nullable=False),
        sa.Column("subject_type", sa.String(length=32), nullable=False),
        sa.Column("subject_id", GUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id",
            "knowledge_type",
            "knowledge_key",
            "action",
            "subject_type",
            "subject_id",
            name="uq_knowledge_policy_scope",
        ),
    )
    op.create_index("ix_knowledge_access_policies_tenant_id", "knowledge_access_policies", ["tenant_id"])
    op.create_index("ix_knowledge_access_policies_subject_id", "knowledge_access_policies", ["subject_id"])

    op.create_table(
        "agent_data_scopes",
        sa.Column("id", GUID(), primary_key=True),
        sa.Column("tenant_id", GUID(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("agent_key", sa.String(length=160), nullable=False),
        sa.Column("object_type", sa.String(length=80), nullable=False),
        sa.Column("object_key", sa.String(length=512), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("effect", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id",
            "agent_key",
            "object_type",
            "object_key",
            "action",
            name="uq_agent_data_scope",
        ),
    )
    op.create_index("ix_agent_data_scopes_tenant_id", "agent_data_scopes", ["tenant_id"])


def downgrade() -> None:
    op.drop_index("ix_agent_data_scopes_tenant_id", table_name="agent_data_scopes")
    op.drop_table("agent_data_scopes")
    op.drop_index("ix_knowledge_access_policies_subject_id", table_name="knowledge_access_policies")
    op.drop_index("ix_knowledge_access_policies_tenant_id", table_name="knowledge_access_policies")
    op.drop_table("knowledge_access_policies")
    op.drop_index("ix_property_access_policies_subject_id", table_name="property_access_policies")
    op.drop_index("ix_property_access_policies_tenant_id", table_name="property_access_policies")
    op.drop_table("property_access_policies")
    op.drop_index("ix_user_departments_department_id", table_name="user_departments")
    op.drop_index("ix_user_departments_user_id", table_name="user_departments")
    op.drop_table("user_departments")
    op.drop_index("ix_object_access_policies_subject_id", table_name="object_access_policies")
    op.drop_index("ix_object_access_policies_tenant_id", table_name="object_access_policies")
    op.drop_table("object_access_policies")
    op.drop_index("ix_departments_parent_department_id", table_name="departments")
    op.drop_index("ix_departments_tenant_id", table_name="departments")
    op.drop_table("departments")
