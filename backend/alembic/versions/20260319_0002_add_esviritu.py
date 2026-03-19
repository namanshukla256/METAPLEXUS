"""add esviritu support

Revision ID: 20260319_0002
Revises: 20260314_0001
Create Date: 2026-03-19 12:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260319_0002"
down_revision = "20260314_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # -- jobs: add analysis_tools column --
    op.add_column(
        "jobs",
        sa.Column("analysis_tools", sa.JSON(), server_default='["kraken2"]', nullable=False),
    )

    # -- job_results: add tool_source and EsViritu-specific columns --
    op.add_column(
        "job_results",
        sa.Column("tool_source", sa.String(32), server_default="kraken2", nullable=False),
    )
    op.add_column("job_results", sa.Column("virus_count", sa.Integer(), nullable=True))
    op.add_column("job_results", sa.Column("total_filtered_reads", sa.Integer(), nullable=True))
    op.add_column("job_results", sa.Column("detected_viruses_json", sa.JSON(), nullable=True))
    op.add_column("job_results", sa.Column("coverage_summary_json", sa.JSON(), nullable=True))

    # SQLite does not support DROP CONSTRAINT directly; use batch mode
    with op.batch_alter_table("job_results") as batch_op:
        batch_op.drop_constraint("uq_job_results_job_id", type_="unique")
        batch_op.create_unique_constraint("uq_job_results_job_tool", ["job_id", "tool_source"])

    # -- job_taxa: add tool_source column --
    op.add_column(
        "job_taxa",
        sa.Column("tool_source", sa.String(32), server_default="kraken2", nullable=False),
    )
    op.create_index("ix_job_taxa_tool_source", "job_taxa", ["job_id", "tool_source"])


def downgrade() -> None:
    op.drop_index("ix_job_taxa_tool_source", table_name="job_taxa")
    op.drop_column("job_taxa", "tool_source")

    with op.batch_alter_table("job_results") as batch_op:
        batch_op.drop_constraint("uq_job_results_job_tool", type_="unique")
        batch_op.create_unique_constraint("uq_job_results_job_id", ["job_id"])

    op.drop_column("job_results", "coverage_summary_json")
    op.drop_column("job_results", "detected_viruses_json")
    op.drop_column("job_results", "total_filtered_reads")
    op.drop_column("job_results", "virus_count")
    op.drop_column("job_results", "tool_source")

    op.drop_column("jobs", "analysis_tools")
