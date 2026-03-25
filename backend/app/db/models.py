from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.core.enums import ArtifactType, FileRole, InputType, JobStatus, RunnerMode, StepName, StepStatus


def enum_column(enum_cls: type, name: str) -> Enum:
    return Enum(enum_cls, name=name, native_enum=False, validate_strings=True)


class Base(DeclarativeBase):
    type_annotation_map = {dict[str, Any]: JSON}


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_email", "email", unique=True),
    )

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    organization: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(32))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean(), default=True, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow, onupdate=datetime.utcnow,
    )

    jobs: Mapped[list["Job"]] = relationship(back_populates="user")
    projects: Mapped[list["Project"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        UniqueConstraint("user_id", "handle", name="uq_projects_user_handle"),
    )

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    handle: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow, onupdate=datetime.utcnow,
    )

    user: Mapped["User"] = relationship(back_populates="projects")
    jobs: Mapped[list["Job"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    sample_name: Mapped[str] = mapped_column(String(255))
    sample_type: Mapped[str] = mapped_column(String(255))
    host_label: Mapped[str] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text())
    database_key: Mapped[str] = mapped_column(String(255))
    analysis_tools: Mapped[dict[str, Any]] = mapped_column(JSON, default=lambda: ["kraken2"])
    runtime_config: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    input_type: Mapped[InputType] = mapped_column(enum_column(InputType, "input_type"))
    status: Mapped[JobStatus] = mapped_column(enum_column(JobStatus, "job_status"))
    runner_mode: Mapped[RunnerMode] = mapped_column(enum_column(RunnerMode, "runner_mode"))
    original_input_dir: Mapped[str] = mapped_column(String(512))
    output_dir: Mapped[str] = mapped_column(String(512))
    log_dir: Mapped[str] = mapped_column(String(512))
    error_message: Mapped[str | None] = mapped_column(Text())
    worker_pid: Mapped[int | None] = mapped_column(Integer())
    attempt_count: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow)
    queued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    user: Mapped["User | None"] = relationship(back_populates="jobs")
    project: Mapped["Project | None"] = relationship(back_populates="jobs")
    files: Mapped[list["JobFile"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    steps: Mapped[list["JobStep"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    results: Mapped[list["JobResult"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    taxa: Mapped[list["JobTaxon"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    artifacts: Mapped[list["JobArtifact"]] = relationship(back_populates="job", cascade="all, delete-orphan")


class JobFile(Base):
    __tablename__ = "job_files"

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    role: Mapped[FileRole] = mapped_column(enum_column(FileRole, "file_role"))
    original_name: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(512))
    extension: Mapped[str] = mapped_column(String(32))
    is_gzipped: Mapped[bool] = mapped_column(default=False, server_default="0")
    size_bytes: Mapped[int] = mapped_column(Integer())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow)

    job: Mapped[Job] = relationship(back_populates="files")


class JobStep(Base):
    __tablename__ = "job_steps"
    __table_args__ = (
        UniqueConstraint("job_id", "step_name", name="uq_job_steps_job_id_step_name"),
    )

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    step_name: Mapped[StepName] = mapped_column(enum_column(StepName, "step_name"))
    status: Mapped[StepStatus] = mapped_column(enum_column(StepStatus, "step_status"))
    message: Mapped[str | None] = mapped_column(Text())
    log_path: Mapped[str | None] = mapped_column(String(512))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    job: Mapped[Job] = relationship(back_populates="steps")


class JobResult(Base):
    __tablename__ = "job_results"
    __table_args__ = (
        UniqueConstraint("job_id", "tool_source", name="uq_job_results_job_tool"),
    )

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    tool_source: Mapped[str] = mapped_column(String(32), default="kraken2", server_default="kraken2")

    # Shared metrics
    total_reads: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    classified_reads: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    unclassified_reads: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    classified_percent: Mapped[float] = mapped_column(Float(), default=0.0, server_default="0")
    top_taxon_name: Mapped[str | None] = mapped_column(String(255))
    top_taxon_percent: Mapped[float | None] = mapped_column(Float())
    dominant_group: Mapped[str | None] = mapped_column(String(255))

    # Kraken2-specific JSON payloads
    kingdom_distribution_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    phylum_distribution_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    top_taxa_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    hierarchy_flow_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    summary_notes_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    # EsViritu-specific columns (nullable, only populated for esviritu results)
    virus_count: Mapped[int | None] = mapped_column(Integer())
    total_filtered_reads: Mapped[int | None] = mapped_column(Integer())
    detected_viruses_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    coverage_summary_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    job: Mapped[Job] = relationship(back_populates="results")


class JobTaxon(Base):
    __tablename__ = "job_taxa"
    __table_args__ = (
        Index("ix_job_taxa_job_id", "job_id"),
        Index("ix_job_taxa_normalized_rank", "normalized_rank"),
        Index("ix_job_taxa_reads_clade", "reads_clade"),
        Index("ix_job_taxa_parent_taxon_id", "parent_taxon_id"),
        Index("ix_job_taxa_tool_source", "job_id", "tool_source"),
    )

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    tool_source: Mapped[str] = mapped_column(String(32), default="kraken2", server_default="kraken2")
    taxon_id: Mapped[int | None] = mapped_column(Integer())
    taxon_name: Mapped[str] = mapped_column(String(255))
    rank_code: Mapped[str] = mapped_column(String(16))
    normalized_rank: Mapped[str] = mapped_column(String(64))
    depth: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    parent_taxon_id: Mapped[int | None] = mapped_column(Integer())
    percent_of_reads: Mapped[float] = mapped_column(Float(), default=0.0, server_default="0")
    reads_direct: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    reads_clade: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    display_order: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow)

    job: Mapped[Job] = relationship(back_populates="taxa")


class JobArtifact(Base):
    __tablename__ = "job_artifacts"
    __table_args__ = (
        Index("ix_job_artifacts_job_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    artifact_type: Mapped[ArtifactType] = mapped_column(enum_column(ArtifactType, "artifact_type"))
    label: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(512))
    mime_type: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int] = mapped_column(Integer())
    sort_order: Mapped[int] = mapped_column(Integer(), default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), default=datetime.utcnow)

    job: Mapped[Job] = relationship(back_populates="artifacts")
