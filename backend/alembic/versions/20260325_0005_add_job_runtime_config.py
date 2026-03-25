"""add job runtime config

Revision ID: 20260325_0005
Revises: 20260321_0004
Create Date: 2026-03-25 12:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260325_0005"
down_revision = "20260321_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "jobs",
        sa.Column("runtime_config", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("jobs", "runtime_config")
