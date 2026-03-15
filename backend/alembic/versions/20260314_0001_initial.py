"""initial schema

Revision ID: 20260314_0001
Revises:
Create Date: 2026-03-14 13:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260314_0001"
down_revision = None
branch_labels = None
depends_on = None


job_status = sa.Enum(
    "pending",
    "queued",
    "running",
    "parsing",
    "complete",
    "failed",
    "canceled",
    name="job_status",
    native_enum=False,
)
step_status = sa.Enum(
    "pending",
    "running",
    "complete",
    "failed",
    "skipped",
    name="step_status",
    native_enum=False,
)
input_type = sa.Enum(
    "single_end",
    "paired_end",
    name="input_type",
    native_enum=False,
)
file_role = sa.Enum(
    "read_1",
    "read_2",
    "report",
    "output",
    "log",
    "derived_json",
    "other",
    name="file_role",
    native_enum=False,
)
artifact_type = sa.Enum(
    "report",
    "output",
    "log",
    "derived_json",
    "other",
    name="artifact_type",
    native_enum=False,
)
runner_mode = sa.Enum(
    "mock",
    "kraken2",
    name="runner_mode",
    native_enum=False,
)
step_name = sa.Enum(
    "upload",
    "queue",
    "kraken2",
    "parse",
    "publish",
    name="step_name",
    native_enum=False,
)


def upgrade() -> None:
    op.create_table(
        "jobs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("sample_name", sa.String(length=255), nullable=False),
        sa.Column("sample_type", sa.String(length=255), nullable=False),
        sa.Column("host_label", sa.String(length=255), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("database_key", sa.String(length=255), nullable=False),
        sa.Column("input_type", input_type, nullable=False),
        sa.Column("status", job_status, nullable=False),
        sa.Column("runner_mode", runner_mode, nullable=False),
        sa.Column("original_input_dir", sa.String(length=512), nullable=False),
        sa.Column("output_dir", sa.String(length=512), nullable=False),
        sa.Column("log_dir", sa.String(length=512), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("worker_pid", sa.Integer(), nullable=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("queued_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_jobs_status", "jobs", ["status"], unique=False)
    op.create_index("ix_jobs_created_at", "jobs", ["created_at"], unique=False)

    op.create_table(
        "job_files",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(length=36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", file_role, nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=False),
        sa.Column("stored_name", sa.String(length=255), nullable=False),
        sa.Column("stored_path", sa.String(length=512), nullable=False),
        sa.Column("extension", sa.String(length=32), nullable=False),
        sa.Column("is_gzipped", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_job_files_job_id", "job_files", ["job_id"], unique=False)

    op.create_table(
        "job_steps",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(length=36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step_name", step_name, nullable=False),
        sa.Column("status", step_status, nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("log_path", sa.String(length=512), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("job_id", "step_name", name="uq_job_steps_job_id_step_name"),
    )
    op.create_index("ix_job_steps_job_id", "job_steps", ["job_id"], unique=False)

    op.create_table(
        "job_results",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(length=36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("total_reads", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("classified_reads", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unclassified_reads", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("classified_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("top_taxon_name", sa.String(length=255), nullable=True),
        sa.Column("top_taxon_percent", sa.Float(), nullable=True),
        sa.Column("dominant_group", sa.String(length=255), nullable=True),
        sa.Column("kingdom_distribution_json", sa.JSON(), nullable=False),
        sa.Column("phylum_distribution_json", sa.JSON(), nullable=False),
        sa.Column("top_taxa_json", sa.JSON(), nullable=False),
        sa.Column("hierarchy_flow_json", sa.JSON(), nullable=False),
        sa.Column("summary_notes_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("job_id", name="uq_job_results_job_id"),
    )

    op.create_table(
        "job_taxa",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(length=36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("taxon_id", sa.Integer(), nullable=True),
        sa.Column("taxon_name", sa.String(length=255), nullable=False),
        sa.Column("rank_code", sa.String(length=16), nullable=False),
        sa.Column("normalized_rank", sa.String(length=64), nullable=False),
        sa.Column("depth", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("parent_taxon_id", sa.Integer(), nullable=True),
        sa.Column("percent_of_reads", sa.Float(), nullable=False, server_default="0"),
        sa.Column("reads_direct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reads_clade", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_job_taxa_job_id", "job_taxa", ["job_id"], unique=False)
    op.create_index("ix_job_taxa_normalized_rank", "job_taxa", ["normalized_rank"], unique=False)
    op.create_index("ix_job_taxa_reads_clade", "job_taxa", ["reads_clade"], unique=False)
    op.create_index("ix_job_taxa_parent_taxon_id", "job_taxa", ["parent_taxon_id"], unique=False)

    op.create_table(
        "job_artifacts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(length=36), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("artifact_type", artifact_type, nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("stored_path", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=255), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_job_artifacts_job_id", "job_artifacts", ["job_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_job_artifacts_job_id", table_name="job_artifacts")
    op.drop_table("job_artifacts")

    op.drop_index("ix_job_taxa_parent_taxon_id", table_name="job_taxa")
    op.drop_index("ix_job_taxa_reads_clade", table_name="job_taxa")
    op.drop_index("ix_job_taxa_normalized_rank", table_name="job_taxa")
    op.drop_index("ix_job_taxa_job_id", table_name="job_taxa")
    op.drop_table("job_taxa")

    op.drop_table("job_results")

    op.drop_index("ix_job_steps_job_id", table_name="job_steps")
    op.drop_table("job_steps")

    op.drop_index("ix_job_files_job_id", table_name="job_files")
    op.drop_table("job_files")

    op.drop_index("ix_jobs_created_at", table_name="jobs")
    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_table("jobs")
