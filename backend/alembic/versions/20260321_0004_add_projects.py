"""add projects

Revision ID: 20260321_0004
Revises: 20260321_0003
Create Date: 2026-03-21 14:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260321_0004"
down_revision = "20260321_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "projects" not in existing_tables:
        op.create_table(
            "projects",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("handle", sa.String(128), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("user_id", "handle", name="uq_projects_user_handle"),
        )

    inspector = sa.inspect(bind)
    project_indexes = {index["name"] for index in inspector.get_indexes("projects")}
    if "ix_projects_user_id" not in project_indexes:
        op.create_index("ix_projects_user_id", "projects", ["user_id"])

    inspector = sa.inspect(bind)
    job_columns = {column["name"] for column in inspector.get_columns("jobs")}
    if "project_id" not in job_columns:
        op.add_column(
            "jobs",
            sa.Column("project_id", sa.Integer(), nullable=True),
        )

    inspector = sa.inspect(bind)
    job_indexes = {index["name"] for index in inspector.get_indexes("jobs")}
    if "ix_jobs_project_id" not in job_indexes:
        op.create_index("ix_jobs_project_id", "jobs", ["project_id"])

    inspector = sa.inspect(bind)
    job_foreign_keys = inspector.get_foreign_keys("jobs")
    has_project_fk = any(
        fk["referred_table"] == "projects" and fk["constrained_columns"] == ["project_id"]
        for fk in job_foreign_keys
    )
    if not has_project_fk:
        with op.batch_alter_table("jobs") as batch_op:
            batch_op.create_foreign_key("fk_jobs_project_id", "projects", ["project_id"], ["id"], ondelete="CASCADE")


def downgrade() -> None:
    op.drop_index("ix_jobs_project_id", table_name="jobs")
    with op.batch_alter_table("jobs") as batch_op:
        batch_op.drop_constraint("fk_jobs_project_id", type_="foreignkey")
        batch_op.drop_column("project_id")
    op.drop_index("ix_projects_user_id", table_name="projects")
    op.drop_table("projects")
