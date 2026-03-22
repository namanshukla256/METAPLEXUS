"""add users and auth

Revision ID: 20260321_0003
Revises: 20260319_0002
Create Date: 2026-03-21 12:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260321_0003"
down_revision = "20260319_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "users" not in existing_tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("email", sa.String(255), nullable=False),
            sa.Column("organization", sa.String(255), nullable=False),
            sa.Column("phone", sa.String(32), nullable=False),
            sa.Column("password_hash", sa.String(255), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    inspector = sa.inspect(bind)
    user_indexes = {index["name"] for index in inspector.get_indexes("users")}
    if "ix_users_email" not in user_indexes:
        op.create_index("ix_users_email", "users", ["email"], unique=True)

    inspector = sa.inspect(bind)
    job_columns = {column["name"] for column in inspector.get_columns("jobs")}
    if "user_id" not in job_columns:
        op.add_column(
            "jobs",
            sa.Column("user_id", sa.Integer(), nullable=True),
        )

    inspector = sa.inspect(bind)
    job_indexes = {index["name"] for index in inspector.get_indexes("jobs")}
    if "ix_jobs_user_id" not in job_indexes:
        op.create_index("ix_jobs_user_id", "jobs", ["user_id"])

    inspector = sa.inspect(bind)
    job_foreign_keys = inspector.get_foreign_keys("jobs")
    has_user_fk = any(
        fk["referred_table"] == "users" and fk["constrained_columns"] == ["user_id"]
        for fk in job_foreign_keys
    )
    if not has_user_fk:
        # SQLite requires batch mode for adding FK constraints.
        with op.batch_alter_table("jobs") as batch_op:
            batch_op.create_foreign_key("fk_jobs_user_id", "users", ["user_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    op.drop_index("ix_jobs_user_id", table_name="jobs")
    with op.batch_alter_table("jobs") as batch_op:
        batch_op.drop_constraint("fk_jobs_user_id", type_="foreignkey")
        batch_op.drop_column("user_id")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
