from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ApiModel
from app.schemas.runtime import JobRuntimeConfig


class JobFileResponse(ApiModel):
    id: int
    role: str
    original_name: str
    stored_name: str
    stored_path: str
    extension: str
    is_gzipped: bool
    size_bytes: int
    created_at: datetime | None = None


class JobStepResponse(ApiModel):
    id: int
    step_name: str
    status: str
    message: str | None = None
    log_path: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ArtifactResponse(ApiModel):
    id: int
    artifact_type: str
    label: str
    stored_path: str
    mime_type: str
    size_bytes: int
    sort_order: int
    created_at: datetime | None = None
    download_path: str


class JobListItemResponse(ApiModel):
    id: str
    sample_name: str
    sample_type: str
    host_label: str
    database_key: str
    project_id: int | None = None
    project_name: str | None = None
    analysis_tools: list[str] = Field(default_factory=lambda: ["kraken2"])
    runtime_config: JobRuntimeConfig
    input_type: str
    status: str
    runner_mode: str
    error_message: str | None = None
    attempt_count: int
    created_at: datetime | None = None
    queued_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    classified_percent: float | None = None
    top_taxon_name: str | None = None


class JobListResponse(ApiModel):
    items: list[JobListItemResponse]
    count: int


class JobDetailResponse(ApiModel):
    id: str
    sample_name: str
    sample_type: str
    host_label: str
    notes: str | None = None
    database_key: str
    project_id: int | None = None
    project_name: str | None = None
    analysis_tools: list[str] = Field(default_factory=lambda: ["kraken2"])
    runtime_config: JobRuntimeConfig
    input_type: str
    status: str
    runner_mode: str
    error_message: str | None = None
    attempt_count: int
    created_at: datetime | None = None
    queued_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    files: list[JobFileResponse]
    steps: list[JobStepResponse]
    artifacts: list[ArtifactResponse]
    log_summary: list[str] = Field(default_factory=list)
    result_snapshot: dict[str, Any] | None = None


class JobMutationResponse(ApiModel):
    id: str
    status: str
    message: str
