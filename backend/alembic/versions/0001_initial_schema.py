"""Initial schema

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2026-09-01
"""

from pathlib import Path

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema_path = Path(__file__).resolve().parents[3] / "database" / "schema.sql"
    op.execute(schema_path.read_text(encoding="utf-8"))


def downgrade() -> None:
    for table in [
        "audit_logs",
        "decision_evidence",
        "decisions",
        "transactions",
        "merchants",
        "policy_chunks",
        "policy_documents",
        "policy_versions",
        "policies",
        "authorizations",
        "agents",
        "users",
        "organizations",
    ]:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
