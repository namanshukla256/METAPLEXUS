from __future__ import annotations

import mimetypes
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import String, case, cast, delete, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.enums import AnalysisTool, ArtifactType, FileRole, InputType, JobStatus, RunnerMode, StepName, StepStatus
from app.db.models import Job, JobArtifact, JobFile, JobResult, JobStep, JobTaxon
from app.schemas.dashboard import DashboardDistributionResponse, DashboardResponse, DashboardSummaryResponse, DashboardTaxonResponse
from app.schemas.databases import DatabaseListResponse, DatabaseOptionResponse
from app.schemas.jobs import ArtifactResponse, JobDetailResponse, JobFileResponse, JobListItemResponse, JobListResponse, JobMutationResponse, JobStepResponse
from app.schemas.results import ResultsSummaryResponse, ResultsTableResponse, ToolResultSummary
from app.schemas.runtime import JobRuntimeConfigInput
from app.services.parser import ParseOutput
from app.services.paths import ensure_job_directories
from app.services.runtime_config import get_job_runtime_config, resolve_runtime_config
from app.services.uploads import build_stored_name, detect_fastq_extension, is_gzipped_filename, save_upload, validate_paired_filenames


STEP_ORDER = [
    StepName.UPLOAD,
    StepName.QUEUE,
    StepName.KRAKEN2,
    StepName.PARSE,
    StepName.ESVIRITU,
    StepName.PARSE_ESVIRITU,
    StepName.PUBLISH,
]
UNSET = object()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def get_job_or_404(session: Session, job_id: str) -> Job:
    statement = (
        select(Job)
        .where(Job.id == job_id)
        .options(
            selectinload(Job.project),
            selectinload(Job.files),
            selectinload(Job.steps),
            selectinload(Job.results),
            selectinload(Job.artifacts),
        )
    )
    job = session.execute(statement).scalar_one_or_none()
    if job is None:
        raise ApiError(
            status_code=404,
            code="job_not_found",
            message=f"Job '{job_id}' was not found.",
        )
    return job


def create_job(
    session: Session,
    settings: Settings,
    *,
    sample_name: str,
    sample_type: str,
    host_label: str,
    notes: str | None,
    database_key: str,
    read_1: UploadFile,
    read_2: UploadFile | None,
    analysis_tools: list[str] | None = None,
    runtime_config: JobRuntimeConfigInput | None = None,
    input_type_override: str | None = None,
    user_id: int | None = None,
    project_id: int | None = None,
) -> Job:
    if not sample_name.strip():
        raise ApiError(status_code=400, code="validation_error", message="`sample_name` is required.")

    # Validate and default analysis_tools
    if not analysis_tools:
        analysis_tools = [AnalysisTool.KRAKEN2.value]
    valid_tools = {t.value for t in AnalysisTool}
    for tool in analysis_tools:
        if tool not in valid_tools:
            raise ApiError(status_code=400, code="validation_error", message=f"Unknown analysis tool: '{tool}'.")
    if not analysis_tools:
        raise ApiError(status_code=400, code="validation_error", message="At least one analysis tool must be selected.")

    has_kraken2 = AnalysisTool.KRAKEN2.value in analysis_tools
    has_esviritu = AnalysisTool.ESVIRITU.value in analysis_tools

    # Validate database_key only when Kraken2 is selected
    if has_kraken2:
        if not database_key.strip():
            raise ApiError(status_code=400, code="validation_error", message="`database_key` is required when Kraken2 is selected.")
        database_path = settings.resolve_database_root(database_key)
        if not database_path.exists():
            raise ApiError(
                status_code=400,
                code="database_not_found",
                message=f"Configured database '{database_key}' does not exist.",
                details={"database_key": database_key, "path": str(database_path)},
            )

    if has_esviritu:
        esviritu_db = settings.resolve_esviritu_db()
        if esviritu_db is None:
            raise ApiError(
                status_code=400,
                code="esviritu_db_not_found",
                message="EsViritu database is not configured or does not exist.",
            )

    read_1_name = read_1.filename or "read_1.fastq"
    detect_fastq_extension(read_1_name)
    read_2_name = read_2.filename if read_2 and read_2.filename else None
    if read_2_name is not None and input_type_override != "long_read":
        detect_fastq_extension(read_2_name)
        validate_paired_filenames(read_1_name, read_2_name)

    job_id = str(uuid4())
    paths = ensure_job_directories(job_id, settings)
    resolved_runtime_config = resolve_runtime_config(settings, runtime_config)
    try:
        stored_read_1 = paths.input_dir / build_stored_name(FileRole.READ_1.value, read_1_name)
        size_1 = save_upload(read_1, stored_read_1)
        file_rows = [
            JobFile(
                job_id=job_id,
                role=FileRole.READ_1,
                original_name=read_1_name,
                stored_name=stored_read_1.name,
                stored_path=str(stored_read_1),
                extension=detect_fastq_extension(read_1_name),
                is_gzipped=is_gzipped_filename(read_1_name),
                size_bytes=size_1,
            )
        ]
        # Determine input type: override for long_read, otherwise auto-detect
        if input_type_override == "long_read":
            input_type = InputType.LONG_READ
        else:
            input_type = InputType.SINGLE_END
        if input_type != InputType.LONG_READ and read_2_name is not None and read_2 is not None:
            stored_read_2 = paths.input_dir / build_stored_name(FileRole.READ_2.value, read_2_name)
            size_2 = save_upload(read_2, stored_read_2)
            file_rows.append(
                JobFile(
                    job_id=job_id,
                    role=FileRole.READ_2,
                    original_name=read_2_name,
                    stored_name=stored_read_2.name,
                    stored_path=str(stored_read_2),
                    extension=detect_fastq_extension(read_2_name),
                    is_gzipped=is_gzipped_filename(read_2_name),
                    size_bytes=size_2,
                )
            )
            input_type = InputType.PAIRED_END

        now = utc_now()
        steps = [
            JobStep(
                job_id=job_id,
                step_name=StepName.UPLOAD,
                status=StepStatus.COMPLETE,
                message="Input files stored successfully.",
                started_at=now,
                completed_at=now,
            ),
            JobStep(
                job_id=job_id,
                step_name=StepName.QUEUE,
                status=StepStatus.COMPLETE,
                message="Job queued for worker pickup.",
                started_at=now,
                completed_at=now,
            ),
        ]
        if has_kraken2:
            steps.append(JobStep(job_id=job_id, step_name=StepName.KRAKEN2, status=StepStatus.PENDING))
            steps.append(JobStep(job_id=job_id, step_name=StepName.PARSE, status=StepStatus.PENDING))
        if has_esviritu:
            steps.append(JobStep(job_id=job_id, step_name=StepName.ESVIRITU, status=StepStatus.PENDING))
            steps.append(JobStep(job_id=job_id, step_name=StepName.PARSE_ESVIRITU, status=StepStatus.PENDING))
        steps.append(JobStep(job_id=job_id, step_name=StepName.PUBLISH, status=StepStatus.PENDING))

        job = Job(
            id=job_id,
            user_id=user_id,
            project_id=project_id,
            sample_name=sample_name.strip(),
            sample_type=sample_type.strip(),
            host_label=host_label.strip(),
            notes=notes.strip() if notes else None,
            database_key=database_key.strip() if database_key else "",
            analysis_tools=analysis_tools,
            runtime_config=resolved_runtime_config.model_dump(mode="json"),
            input_type=input_type,
            status=JobStatus.QUEUED,
            runner_mode=RunnerMode(settings.runner_mode.value),
            original_input_dir=str(paths.input_dir),
            output_dir=str(paths.output_dir),
            log_dir=str(paths.log_dir),
            queued_at=now,
        )
        session.add(job)
        session.add_all(file_rows + steps)
        session.commit()
        return get_job_or_404(session, job_id)
    except Exception:
        shutil.rmtree(paths.base_dir, ignore_errors=True)
        raise


def create_batch_jobs(
    session: Session,
    settings: Settings,
    *,
    files: list[UploadFile],
    samples: list[dict],
) -> dict:
    from app.schemas.batch import BatchJobCreated, BatchJobError

    file_map: dict[str, UploadFile] = {f.filename: f for f in files}
    created: list[BatchJobCreated] = []
    errors: list[BatchJobError] = []

    for entry in samples:
        name = entry.get("sample_name", "unknown")
        r1_name = entry.get("read_1_filename")
        r2_name = entry.get("read_2_filename")
        r1_file = file_map.get(r1_name) if r1_name else None
        r2_file = file_map.get(r2_name) if r2_name else None

        if not r1_file:
            errors.append(BatchJobError(sample_name=name, error=f"File not found: {r1_name}"))
            continue

        try:
            job_detail = create_job(
                session,
                settings,
                sample_name=name,
                sample_type=entry.get("sample_type", "WGS"),
                host_label=entry.get("host_label", "None"),
                notes=entry.get("notes"),
                database_key=entry.get("database_key", ""),
                read_1=r1_file,
                read_2=r2_file,
                analysis_tools=entry.get("analysis_tools", [AnalysisTool.KRAKEN2.value]),
                runtime_config=entry.get("runtime_config"),
            )
            created.append(BatchJobCreated(id=job_detail.id, sample_name=name, status=job_detail.status))
        except Exception as exc:
            errors.append(BatchJobError(sample_name=name, error=str(exc)))

    return {
        "created": created,
        "errors": errors,
        "total_submitted": len(samples),
        "total_created": len(created),
        "total_errors": len(errors),
    }


def step_sort_key(step: JobStep) -> int:
    return STEP_ORDER.index(step.step_name) if step.step_name in STEP_ORDER else len(STEP_ORDER)


def set_step_status(
    job: Job,
    step_name: StepName,
    *,
    status: StepStatus,
    message: str | None | object = UNSET,
    log_path: str | None | object = UNSET,
    started_at: datetime | None | object = UNSET,
    completed_at: datetime | None | object = UNSET,
) -> None:
    for step in job.steps:
        if step.step_name == step_name:
            step.status = status
            if message is not UNSET:
                step.message = message
            if log_path is not UNSET:
                step.log_path = log_path
            if started_at is not UNSET:
                step.started_at = started_at
            if completed_at is not UNSET:
                step.completed_at = completed_at
            return


def list_jobs(
    session: Session,
    status: JobStatus | None,
    search: str | None,
    settings: Settings,
    *,
    project_id: int | None = None,
) -> JobListResponse:
    from app.db.models import Project
    statement = (
        select(Job, JobResult.classified_percent, JobResult.top_taxon_name, Project.name.label("project_name"))
        .outerjoin(JobResult, JobResult.job_id == Job.id)
        .outerjoin(Project, Project.id == Job.project_id)
        .order_by(Job.created_at.desc())
    )
    if status is not None:
        statement = statement.where(Job.status == status)
    if project_id is not None:
        statement = statement.where(Job.project_id == project_id)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Job.sample_name.ilike(pattern),
                Job.sample_type.ilike(pattern),
                Job.host_label.ilike(pattern),
                Job.database_key.ilike(pattern),
                Job.notes.ilike(pattern),
            )
        )
    rows = session.execute(statement).all()
    items = [
        JobListItemResponse(
            id=job.id,
            sample_name=job.sample_name,
            sample_type=job.sample_type,
            host_label=job.host_label,
            database_key=job.database_key,
            project_id=job.project_id,
            project_name=project_name,
            analysis_tools=job.analysis_tools or ["kraken2"],
            runtime_config=get_job_runtime_config(job, settings),
            input_type=job.input_type.value,
            status=job.status.value,
            runner_mode=job.runner_mode.value,
            error_message=job.error_message,
            attempt_count=job.attempt_count,
            created_at=job.created_at,
            queued_at=job.queued_at,
            started_at=job.started_at,
            completed_at=job.completed_at,
            classified_percent=classified_percent,
            top_taxon_name=top_taxon_name,
        )
        for job, classified_percent, top_taxon_name, project_name in rows
    ]
    return JobListResponse(items=items, count=len(items))


def list_available_databases(settings: Settings) -> DatabaseListResponse:
    root = settings.kraken2_db_root.resolve()
    items: list[DatabaseOptionResponse] = []
    if root.exists():
        for child in sorted(root.iterdir(), key=lambda item: item.name.lower()):
            if not child.is_dir():
                continue
            if not any((child / marker).exists() for marker in ("hash.k2d", "taxo.k2d", "opts.k2d")):
                continue
            items.append(
                DatabaseOptionResponse(
                    key=child.name,
                    label=child.name.replace("_", " "),
                    path=str(child),
                )
            )
    esviritu_available = settings.resolve_esviritu_db() is not None
    return DatabaseListResponse(items=items, esviritu_available=esviritu_available)


def get_dashboard(session: Session, settings: Settings) -> DashboardResponse:
    counts = session.execute(
        select(
            func.count(Job.id),
            func.sum(case((Job.status == JobStatus.QUEUED, 1), else_=0)),
            func.sum(
                case(
                    (Job.status.in_([JobStatus.PENDING, JobStatus.RUNNING, JobStatus.PARSING]), 1),
                    else_=0,
                )
            ),
            func.sum(case((Job.status == JobStatus.COMPLETE, 1), else_=0)),
            func.sum(case((Job.status == JobStatus.FAILED, 1), else_=0)),
            func.sum(case((Job.status == JobStatus.CANCELED, 1), else_=0)),
            func.avg(JobResult.classified_percent),
        ).outerjoin(JobResult, JobResult.job_id == Job.id)
    ).one()
    recent_items = list_jobs(session, None, None, settings).items[:8]
    completed_results = session.execute(
        select(JobResult)
        .join(Job, Job.id == JobResult.job_id)
        .where(Job.status == JobStatus.COMPLETE)
        .order_by(Job.completed_at.desc(), Job.created_at.desc())
        .limit(8)
    ).scalars()
    top_taxa_rollup: dict[str, dict[str, float | int]] = {}
    distribution_rollup: dict[str, dict[str, float | int]] = {}
    for result in completed_results:
        for item in result.top_taxa_json.get("items", [])[:6]:
            name = item.get("taxon_name")
            if not name:
                continue
            bucket = top_taxa_rollup.setdefault(name, {"percent_total": 0.0, "sample_count": 0})
            bucket["percent_total"] += float(item.get("percent_of_reads", 0.0))
            bucket["sample_count"] += 1
        for item in result.phylum_distribution_json.get("items", [])[:8]:
            name = item.get("taxon_name")
            if not name:
                continue
            bucket = distribution_rollup.setdefault(name, {"percent_total": 0.0, "sample_count": 0})
            bucket["percent_total"] += float(item.get("percent_of_reads", 0.0))
            bucket["sample_count"] += 1
    top_taxa = [
        DashboardTaxonResponse(
            taxon_name=name,
            average_percent=round(values["percent_total"] / max(values["sample_count"], 1), 3),
            sample_count=int(values["sample_count"]),
        )
        for name, values in sorted(
            top_taxa_rollup.items(),
            key=lambda item: (item[1]["percent_total"], item[1]["sample_count"]),
            reverse=True,
        )[:8]
    ]
    recent_distribution = [
        DashboardDistributionResponse(
            taxon_name=name,
            average_percent=round(values["percent_total"] / max(values["sample_count"], 1), 3),
        )
        for name, values in sorted(
            distribution_rollup.items(),
            key=lambda item: (item[1]["percent_total"], item[1]["sample_count"]),
            reverse=True,
        )[:6]
    ]
    return DashboardResponse(
        runner_mode=settings.runner_mode.value,
        workspace_empty=(counts[0] or 0) == 0,
        summary=DashboardSummaryResponse(
            total_jobs=counts[0] or 0,
            queued_jobs=counts[1] or 0,
            running_jobs=counts[2] or 0,
            completed_jobs=counts[3] or 0,
            failed_jobs=counts[4] or 0,
            canceled_jobs=counts[5] or 0,
            average_classified_percent=round(counts[6], 3) if counts[6] is not None else None,
        ),
        recent_jobs=recent_items,
        top_taxa=top_taxa,
        recent_distribution=recent_distribution,
    )


def serialize_files(job: Job) -> list[JobFileResponse]:
    return [JobFileResponse.model_validate(file_row) for file_row in sorted(job.files, key=lambda item: item.id)]


def artifact_download_path(job_id: str, artifact_id: int) -> str:
    return f"/api/v1/jobs/{job_id}/artifacts/{artifact_id}/download"


def serialize_artifacts(job: Job) -> list[ArtifactResponse]:
    ordered = sorted(job.artifacts, key=lambda item: (item.sort_order, item.id))
    return [
        ArtifactResponse(
            id=artifact.id,
            artifact_type=artifact.artifact_type.value,
            label=artifact.label,
            stored_path=artifact.stored_path,
            mime_type=artifact.mime_type,
            size_bytes=artifact.size_bytes,
            sort_order=artifact.sort_order,
            created_at=artifact.created_at,
            download_path=artifact_download_path(job.id, artifact.id),
        )
        for artifact in ordered
    ]


def serialize_steps(job: Job) -> list[JobStepResponse]:
    ordered = sorted(job.steps, key=step_sort_key)
    return [JobStepResponse.model_validate(step) for step in ordered]


def read_log_summary(job: Job, lines: int = 20) -> list[str]:
    log_paths = [Path(artifact.stored_path) for artifact in job.artifacts if artifact.artifact_type == ArtifactType.LOG]
    if not log_paths:
        log_paths = [Path(step.log_path) for step in job.steps if step.log_path]
    if not log_paths:
        return []
    target = sorted(log_paths)[-1]
    if not target.exists():
        return []
    with target.open("r", encoding="utf-8") as handle:
        content = handle.readlines()
    return [line.rstrip("\n") for line in content[-lines:]]


def _get_primary_result(job: Job) -> JobResult | None:
    """Return the first result (preferring kraken2) for backward-compatible snapshot."""
    if not job.results:
        return None
    for r in job.results:
        if r.tool_source == AnalysisTool.KRAKEN2.value:
            return r
    return job.results[0]


def build_job_detail(job: Job, settings: Settings) -> JobDetailResponse:
    result_snapshot = None
    primary = _get_primary_result(job)
    if primary is not None:
        result_snapshot = {
            "total_reads": primary.total_reads,
            "classified_reads": primary.classified_reads,
            "unclassified_reads": primary.unclassified_reads,
            "classified_percent": primary.classified_percent,
            "top_taxon_name": primary.top_taxon_name,
            "top_taxon_percent": primary.top_taxon_percent,
            "dominant_group": primary.dominant_group,
        }
    return JobDetailResponse(
        id=job.id,
        sample_name=job.sample_name,
        sample_type=job.sample_type,
        host_label=job.host_label,
        notes=job.notes,
        database_key=job.database_key,
        project_id=job.project_id,
        project_name=job.project.name if job.project else None,
        analysis_tools=job.analysis_tools or ["kraken2"],
        runtime_config=get_job_runtime_config(job, settings),
        input_type=job.input_type.value,
        status=job.status.value,
        runner_mode=job.runner_mode.value,
        error_message=job.error_message,
        attempt_count=job.attempt_count,
        created_at=job.created_at,
        queued_at=job.queued_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        files=serialize_files(job),
        steps=serialize_steps(job),
        artifacts=serialize_artifacts(job),
        log_summary=read_log_summary(job),
        result_snapshot=result_snapshot,
    )


def cancel_job(session: Session, job_id: str) -> JobMutationResponse:
    job = get_job_or_404(session, job_id)
    now = utc_now()
    if job.status in {JobStatus.QUEUED, JobStatus.PENDING}:
        job.status = JobStatus.CANCELED
        job.cancel_requested_at = now
        job.completed_at = now
        job.error_message = "Canceled by user before worker execution."
        set_step_status(
            job,
            StepName.QUEUE,
            status=StepStatus.COMPLETE,
            message="Job was removed from the queue by the user.",
            completed_at=now,
        )
        tools = job.analysis_tools or [AnalysisTool.KRAKEN2.value]
        skip_steps = []
        if AnalysisTool.KRAKEN2.value in tools:
            skip_steps.extend([StepName.KRAKEN2, StepName.PARSE])
        if AnalysisTool.ESVIRITU.value in tools:
            skip_steps.extend([StepName.ESVIRITU, StepName.PARSE_ESVIRITU])
        skip_steps.append(StepName.PUBLISH)
        for step_name in skip_steps:
            set_step_status(
                job,
                step_name,
                status=StepStatus.SKIPPED,
                message="Skipped because the job was canceled.",
                completed_at=now,
            )
        session.add(job)
        session.commit()
        return JobMutationResponse(id=job.id, status=job.status.value, message="Queued job canceled.")
    if job.status in {JobStatus.RUNNING, JobStatus.PARSING}:
        job.cancel_requested_at = now
        # Check if worker is actually alive
        worker_alive = False
        if job.worker_pid:
            import os
            try:
                os.kill(job.worker_pid, 0)
                worker_alive = True
            except (OSError, ProcessLookupError):
                worker_alive = False
        if worker_alive:
            job.error_message = "Cancellation requested by user."
            session.add(job)
            session.commit()
            return JobMutationResponse(
                id=job.id,
                status=job.status.value,
                message="Cancellation requested. The worker will stop the job best-effort.",
            )
        # No active worker — cancel immediately
        job.status = JobStatus.CANCELED
        job.completed_at = now
        job.error_message = "Canceled by user (no active worker found)."
        for step in job.steps:
            if step.status in {StepStatus.RUNNING, StepStatus.PENDING}:
                step.status = StepStatus.SKIPPED
                step.message = "Skipped — job was canceled."
                step.completed_at = now
        session.add(job)
        session.commit()
        return JobMutationResponse(id=job.id, status=job.status.value, message="Job canceled.")
    raise ApiError(
        status_code=409,
        code="invalid_job_state",
        message=f"Job '{job.id}' cannot be canceled from status '{job.status.value}'.",
    )


def delete_job(session: Session, job_id: str) -> JobMutationResponse:
    job = get_job_or_404(session, job_id)
    if job.status in {JobStatus.RUNNING, JobStatus.PARSING}:
        raise ApiError(
            status_code=409,
            code="invalid_job_state",
            message=f"Cannot delete job '{job.sample_name}' while it is {job.status.value}. Cancel it first.",
        )
    sample_name = job.sample_name
    job_dir = Path(job.original_input_dir).parent
    session.delete(job)
    session.commit()
    if job_dir.exists():
        shutil.rmtree(job_dir, ignore_errors=True)
    return JobMutationResponse(id=job_id, status="deleted", message=f"Job '{sample_name}' deleted.")


def clear_directory_contents(directory: Path) -> None:
    if not directory.exists():
        return
    for child in directory.iterdir():
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink(missing_ok=True)


def retry_job(session: Session, job_id: str) -> JobMutationResponse:
    job = get_job_or_404(session, job_id)
    if job.status not in {JobStatus.FAILED, JobStatus.CANCELED}:
        raise ApiError(
            status_code=409,
            code="invalid_job_state",
            message="Only failed or canceled jobs can be retried.",
        )
    clear_directory_contents(Path(job.output_dir))
    clear_directory_contents(Path(job.log_dir))
    session.execute(delete(JobTaxon).where(JobTaxon.job_id == job.id))
    session.execute(delete(JobArtifact).where(JobArtifact.job_id == job.id))
    session.execute(
        delete(JobFile).where(
            JobFile.job_id == job.id,
            JobFile.role.not_in([FileRole.READ_1, FileRole.READ_2]),
        )
    )
    session.execute(delete(JobResult).where(JobResult.job_id == job.id))
    now = utc_now()
    job.status = JobStatus.QUEUED
    job.error_message = None
    job.queued_at = now
    job.started_at = None
    job.completed_at = None
    job.cancel_requested_at = None
    job.worker_pid = None
    job.attempt_count += 1
    set_step_status(
        job,
        StepName.QUEUE,
        status=StepStatus.COMPLETE,
        message="Job requeued for worker pickup.",
        started_at=now,
        completed_at=now,
    )
    # Reset all tool-specific steps that exist on this job
    tools = job.analysis_tools or [AnalysisTool.KRAKEN2.value]
    tool_steps = []
    if AnalysisTool.KRAKEN2.value in tools:
        tool_steps.extend([StepName.KRAKEN2, StepName.PARSE])
    if AnalysisTool.ESVIRITU.value in tools:
        tool_steps.extend([StepName.ESVIRITU, StepName.PARSE_ESVIRITU])
    tool_steps.append(StepName.PUBLISH)
    for step_name in tool_steps:
        set_step_status(
            job,
            step_name,
            status=StepStatus.PENDING,
            message=None,
            log_path=None,
            started_at=None,
            completed_at=None,
        )
    session.add(job)
    session.commit()
    return JobMutationResponse(id=job.id, status=job.status.value, message="Job requeued.")


def register_artifact(
    session: Session,
    *,
    job: Job,
    artifact_type: ArtifactType,
    role: FileRole,
    label: str,
    path: Path,
    sort_order: int,
) -> None:
    if not path.exists():
        return
    mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    artifact = JobArtifact(
        job_id=job.id,
        artifact_type=artifact_type,
        label=label,
        stored_path=str(path),
        mime_type=mime_type,
        size_bytes=path.stat().st_size,
        sort_order=sort_order,
    )
    job_file = JobFile(
        job_id=job.id,
        role=role,
        original_name=path.name,
        stored_name=path.name,
        stored_path=str(path),
        extension=path.suffix,
        is_gzipped=path.suffix == ".gz",
        size_bytes=path.stat().st_size,
    )
    session.add(artifact)
    session.add(job_file)


def publish_parse_output(
    session: Session,
    *,
    job: Job,
    parse_output: ParseOutput,
    report_path: Path,
    output_path: Path,
    log_path: Path,
    derived_paths: dict[str, Path],
    tool_source: str = "kraken2",
) -> None:
    # Clean up previous results for this tool only
    session.execute(delete(JobTaxon).where(JobTaxon.job_id == job.id, JobTaxon.tool_source == tool_source))
    session.execute(delete(JobResult).where(JobResult.job_id == job.id, JobResult.tool_source == tool_source))
    session.flush()
    session.add_all(
        [
            JobTaxon(
                job_id=job.id,
                tool_source=tool_source,
                taxon_id=row.taxon_id,
                taxon_name=row.taxon_name,
                rank_code=row.rank_code,
                normalized_rank=row.normalized_rank,
                depth=row.depth,
                parent_taxon_id=row.parent_taxon_id,
                percent_of_reads=row.percent_of_reads,
                reads_direct=row.reads_direct,
                reads_clade=row.reads_clade,
                display_order=row.display_order,
            )
            for row in parse_output.rows
        ]
    )
    metrics = parse_output.summary_metrics
    session.add(
        JobResult(
            job_id=job.id,
            tool_source=tool_source,
            total_reads=metrics["total_reads"],
            classified_reads=metrics["classified_reads"],
            unclassified_reads=metrics["unclassified_reads"],
            classified_percent=metrics["classified_percent"],
            top_taxon_name=metrics["top_taxon_name"],
            top_taxon_percent=metrics["top_taxon_percent"],
            dominant_group=metrics["dominant_group"],
            kingdom_distribution_json={"items": parse_output.kingdom_distribution},
            phylum_distribution_json={"items": parse_output.phylum_distribution},
            top_taxa_json={"items": parse_output.top_taxa},
            hierarchy_flow_json={"items": parse_output.hierarchy_flow},
            summary_notes_json=parse_output.summary_notes,
        )
    )
    register_artifact(
        session,
        job=job,
        artifact_type=ArtifactType.REPORT,
        role=FileRole.REPORT,
        label="Kraken2 report",
        path=report_path,
        sort_order=10,
    )
    register_artifact(
        session,
        job=job,
        artifact_type=ArtifactType.OUTPUT,
        role=FileRole.OUTPUT,
        label="Kraken2 output",
        path=output_path,
        sort_order=20,
    )
    register_artifact(
        session,
        job=job,
        artifact_type=ArtifactType.LOG,
        role=FileRole.LOG,
        label="Runner log",
        path=log_path,
        sort_order=30,
    )
    for index, (name, path) in enumerate(sorted(derived_paths.items()), start=40):
        register_artifact(
            session,
            job=job,
            artifact_type=ArtifactType.DERIVED_JSON,
            role=FileRole.DERIVED_JSON,
            label=name,
            path=path,
            sort_order=index,
        )


def publish_esviritu_output(
    session: Session,
    *,
    job: Job,
    parse_output,
    log_path: Path,
    derived_paths: dict[str, Path],
    esviritu_output_dir: Path,
) -> None:
    from app.services.esviritu_parser import EsVirituParseOutput

    tool_source = AnalysisTool.ESVIRITU.value
    session.execute(delete(JobTaxon).where(JobTaxon.job_id == job.id, JobTaxon.tool_source == tool_source))
    session.execute(delete(JobResult).where(JobResult.job_id == job.id, JobResult.tool_source == tool_source))
    session.flush()

    # Add taxonomy rows from EsViritu
    session.add_all(
        [
            JobTaxon(
                job_id=job.id,
                tool_source=tool_source,
                taxon_id=row.get("taxon_id"),
                taxon_name=row["taxon_name"],
                rank_code=row["rank_code"],
                normalized_rank=row["normalized_rank"],
                depth=row.get("depth", 0),
                parent_taxon_id=row.get("parent_taxon_id"),
                percent_of_reads=row.get("percent_of_reads", 0.0),
                reads_direct=row.get("reads_direct", 0),
                reads_clade=row.get("reads_clade", 0),
                display_order=row.get("display_order", 0),
            )
            for row in parse_output.taxonomy_rows
        ]
    )

    metrics = parse_output.summary_metrics
    session.add(
        JobResult(
            job_id=job.id,
            tool_source=tool_source,
            total_reads=metrics.get("total_filtered_reads", 0),
            classified_reads=metrics.get("total_viral_reads", 0),
            unclassified_reads=max(
                metrics.get("total_filtered_reads", 0) - metrics.get("total_viral_reads", 0), 0
            ),
            classified_percent=metrics.get("viral_percent", 0.0),
            top_taxon_name=metrics.get("top_virus_name"),
            top_taxon_percent=metrics.get("top_virus_rpkmf"),
            dominant_group="virus",
            virus_count=metrics.get("virus_count", 0),
            total_filtered_reads=metrics.get("total_filtered_reads", 0),
            detected_viruses_json={"items": parse_output.top_viruses},
            coverage_summary_json={"items": parse_output.family_distribution},
        )
    )

    # Register EsViritu artifacts
    register_artifact(
        session,
        job=job,
        artifact_type=ArtifactType.ESVIRITU_REPORT,
        role=FileRole.ESVIRITU_REPORT,
        label="EsViritu detected viruses",
        path=esviritu_output_dir / f"{job.sample_name}.detected_virus.info.tsv",
        sort_order=100,
    )
    register_artifact(
        session,
        job=job,
        artifact_type=ArtifactType.ESVIRITU_OUTPUT,
        role=FileRole.ESVIRITU_OUTPUT,
        label="EsViritu taxonomy profile",
        path=esviritu_output_dir / f"{job.sample_name}.tax_profile.tsv",
        sort_order=110,
    )
    register_artifact(
        session,
        job=job,
        artifact_type=ArtifactType.LOG,
        role=FileRole.LOG,
        label="EsViritu log",
        path=log_path,
        sort_order=120,
    )
    # Register the interactive HTML report (try both known naming patterns)
    for html_name in [
        f"{job.sample_name}_EsViritu_reactable.html",
        f"{job.sample_name}.batch_detected_viruses.html",
    ]:
        html_report = esviritu_output_dir / html_name
        if html_report.exists():
            register_artifact(
                session,
                job=job,
                artifact_type=ArtifactType.ESVIRITU_REPORT,
                role=FileRole.ESVIRITU_REPORT,
                label="EsViritu HTML report",
                path=html_report,
                sort_order=130,
            )
            break
    for index, (name, path) in enumerate(sorted(derived_paths.items()), start=140):
        register_artifact(
            session,
            job=job,
            artifact_type=ArtifactType.DERIVED_JSON,
            role=FileRole.DERIVED_JSON,
            label=name,
            path=path,
            sort_order=index,
        )


def get_artifacts(session: Session, job_id: str) -> list[ArtifactResponse]:
    job = get_job_or_404(session, job_id)
    return serialize_artifacts(job)


def get_artifact_download(session: Session, job_id: str, artifact_id: int) -> FileResponse:
    job = get_job_or_404(session, job_id)
    artifact = next((item for item in job.artifacts if item.id == artifact_id), None)
    if artifact is None:
        raise ApiError(
            status_code=404,
            code="artifact_not_found",
            message=f"Artifact '{artifact_id}' was not found for job '{job_id}'.",
        )
    file_path = Path(artifact.stored_path).resolve()
    data_root = Path(job.output_dir).resolve().parents[1]
    if not file_path.exists():
        raise ApiError(
            status_code=404,
            code="artifact_missing",
            message="Artifact file is missing from disk.",
            details={"path": str(file_path)},
        )
    if data_root not in file_path.parents:
        raise ApiError(
            status_code=403,
            code="artifact_access_denied",
            message="Artifact path is outside the job data directory.",
        )
    return FileResponse(path=file_path, media_type=artifact.mime_type, filename=file_path.name)


def get_results_summary(session: Session, job_id: str) -> ResultsSummaryResponse:
    job = get_job_or_404(session, job_id)
    if not job.results:
        raise ApiError(
            status_code=409,
            code="results_not_ready",
            message=f"Results are not ready for job '{job_id}'.",
        )

    tool_results: dict[str, ToolResultSummary] = {}
    for result in job.results:
        ts = result.tool_source
        if ts == AnalysisTool.KRAKEN2.value:
            tool_results[ts] = ToolResultSummary(
                tool_source=ts,
                classification_overview=result.summary_notes_json.get("classification_overview", ""),
                summary_metrics={
                    "total_reads": result.total_reads,
                    "classified_reads": result.classified_reads,
                    "unclassified_reads": result.unclassified_reads,
                    "classified_percent": result.classified_percent,
                    "top_taxon_name": result.top_taxon_name,
                    "top_taxon_percent": result.top_taxon_percent,
                    "dominant_group": result.dominant_group,
                },
                top_taxa=result.top_taxa_json.get("items", []),
                phylum_distribution=result.phylum_distribution_json.get("items", []),
                kingdom_distribution=result.kingdom_distribution_json.get("items", []),
                hierarchy_flow=result.hierarchy_flow_json.get("items", []),
            )
        elif ts == AnalysisTool.ESVIRITU.value:
            tool_results[ts] = ToolResultSummary(
                tool_source=ts,
                classification_overview=f"Detected {result.virus_count or 0} viruses from {result.total_filtered_reads or 0} filtered reads.",
                summary_metrics={
                    "total_reads": result.total_reads,
                    "classified_reads": result.classified_reads,
                    "unclassified_reads": result.unclassified_reads,
                    "classified_percent": result.classified_percent,
                    "top_taxon_name": result.top_taxon_name,
                    "top_taxon_percent": result.top_taxon_percent,
                    "dominant_group": result.dominant_group,
                },
                virus_count=result.virus_count,
                total_filtered_reads=result.total_filtered_reads,
                top_viruses=(result.detected_viruses_json or {}).get("items", []),
                family_distribution=(result.coverage_summary_json or {}).get("items", []),
                html_report_url=f"/api/v1/jobs/{job.id}/esviritu-report",
            )

    # Backward-compatible flat fields from primary result
    primary = _get_primary_result(job)
    return ResultsSummaryResponse(
        job_id=job.id,
        status=job.status.value,
        analysis_tools=job.analysis_tools or ["kraken2"],
        tool_results=tool_results,
        classification_overview=primary.summary_notes_json.get("classification_overview", "") if primary else "",
        summary_metrics={
            "total_reads": primary.total_reads,
            "classified_reads": primary.classified_reads,
            "unclassified_reads": primary.unclassified_reads,
            "classified_percent": primary.classified_percent,
            "top_taxon_name": primary.top_taxon_name,
            "top_taxon_percent": primary.top_taxon_percent,
            "dominant_group": primary.dominant_group,
        } if primary else {},
        top_taxa=primary.top_taxa_json.get("items", []) if primary else [],
        phylum_distribution=primary.phylum_distribution_json.get("items", []) if primary else [],
        kingdom_distribution=primary.kingdom_distribution_json.get("items", []) if primary else [],
        hierarchy_flow=primary.hierarchy_flow_json.get("items", []) if primary else [],
        artifact_links=serialize_artifacts(job),
    )


def get_results_table(
    session: Session,
    job_id: str,
    *,
    search: str | None,
    rank: str | None,
    page: int,
    page_size: int,
    tool_source: str = "kraken2",
) -> ResultsTableResponse:
    job = get_job_or_404(session, job_id)
    if not job.results:
        raise ApiError(
            status_code=409,
            code="results_not_ready",
            message=f"Results are not ready for job '{job_id}'.",
        )
    statement = select(JobTaxon).where(JobTaxon.job_id == job_id, JobTaxon.tool_source == tool_source)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                JobTaxon.taxon_name.ilike(pattern),
                cast(JobTaxon.taxon_id, String).ilike(pattern),
            )
        )
    if rank:
        statement = statement.where(JobTaxon.normalized_rank == rank)
    count_statement = select(func.count()).select_from(statement.subquery())
    total = session.execute(count_statement).scalar_one()
    rows = session.execute(
        statement.order_by(JobTaxon.reads_clade.desc(), JobTaxon.display_order.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars()
    items = [
        {
            "taxon_id": row.taxon_id,
            "taxon_name": row.taxon_name,
            "rank_code": row.rank_code,
            "normalized_rank": row.normalized_rank,
            "depth": row.depth,
            "parent_taxon_id": row.parent_taxon_id,
            "percent_of_reads": row.percent_of_reads,
            "reads_direct": row.reads_direct,
            "reads_clade": row.reads_clade,
            "display_order": row.display_order,
        }
        for row in rows
    ]
    return ResultsTableResponse(
        job_id=job_id,
        tool_source=tool_source,
        page=page,
        page_size=page_size,
        total=total,
        items=items,
    )


# ── Compare ───────────────────────────────────────────────────

def _compute_shannon(proportions: list[float]) -> float:
    import math
    return -sum(p * math.log(p) for p in proportions if p > 0)


def _compute_simpson(proportions: list[float]) -> float:
    return 1.0 - sum(p * p for p in proportions)


def get_comparison(
    session: Session,
    job_ids: list[str],
    *,
    rank: str = "species",
    min_percent: float = 0.0,
    limit: int = 20,
):
    from app.schemas.compare import (
        CompareJobSummary, CompareOverlap, CompareResponse,
        CompareTaxonEntry, StackedCompositionEntry,
    )

    jobs = session.query(Job).filter(Job.id.in_(job_ids)).all()
    found_ids = {j.id for j in jobs}
    for jid in job_ids:
        if jid not in found_ids:
            raise ApiError(status_code=404, code="job_not_found", message=f"Job {jid} not found.")
    for j in jobs:
        if j.status != JobStatus.COMPLETE:
            raise ApiError(status_code=400, code="job_not_complete", message=f"Job '{j.sample_name}' is not complete (status: {j.status.value}).")

    summaries: list[CompareJobSummary] = []
    per_job_taxa_names: dict[str, set[str]] = {}
    all_taxa: dict[str, dict] = {}
    stacked: dict[str, list[StackedCompositionEntry]] = {}

    for job in jobs:
        r: JobResult | None = _get_primary_result(job)

        # Diversity indices from species-level data
        species_taxa = (
            session.query(JobTaxon)
            .filter(JobTaxon.job_id == job.id, JobTaxon.normalized_rank == "species")
            .all()
        )
        species_pcts = [t.percent_of_reads / 100.0 for t in species_taxa if t.percent_of_reads > 0]
        total_p = sum(species_pcts) or 1.0
        proportions = [p / total_p for p in species_pcts]
        shannon = round(_compute_shannon(proportions), 3) if proportions else None
        simpson = round(_compute_simpson(proportions), 3) if proportions else None

        # Query taxa at the requested rank
        rank_taxa = (
            session.query(JobTaxon)
            .filter(JobTaxon.job_id == job.id, JobTaxon.normalized_rank == rank)
            .order_by(JobTaxon.reads_clade.desc())
            .all()
        )
        total_taxa_count = len(rank_taxa)

        # Filter by min_percent
        rank_taxa = [t for t in rank_taxa if t.percent_of_reads >= min_percent]

        summaries.append(CompareJobSummary(
            job_id=job.id,
            sample_name=job.sample_name,
            database_key=job.database_key,
            total_reads=r.total_reads if r else 0,
            classified_reads=r.classified_reads if r else 0,
            classified_percent=r.classified_percent if r else 0,
            top_taxon_name=r.top_taxon_name if r else None,
            top_taxon_percent=r.top_taxon_percent if r else None,
            shannon_index=shannon,
            simpson_index=simpson,
            total_taxa_count=total_taxa_count,
        ))

        # Build stacked composition for this job
        job_stacked: list[StackedCompositionEntry] = []
        taxa_names: set[str] = set()
        for t in rank_taxa[:limit]:
            taxa_names.add(t.taxon_name)
            job_stacked.append(StackedCompositionEntry(
                taxon_name=t.taxon_name,
                taxon_id=t.taxon_id,
                percent=t.percent_of_reads,
            ))
            if t.taxon_name not in all_taxa:
                all_taxa[t.taxon_name] = {"_rank": t.normalized_rank, "_taxon_id": t.taxon_id}
            all_taxa[t.taxon_name][job.id] = t.percent_of_reads
        stacked[job.id] = job_stacked
        per_job_taxa_names[job.id] = taxa_names

    # Merged taxa
    merged: list[CompareTaxonEntry] = []
    for name, data in sorted(all_taxa.items(), key=lambda x: max((v for k, v in x[1].items() if k not in ("_rank", "_taxon_id")), default=0), reverse=True):
        per_job = {jid: data.get(jid, 0) for jid in job_ids}
        merged.append(CompareTaxonEntry(
            taxon_name=name,
            normalized_rank=data.get("_rank", rank),
            taxon_id=data.get("_taxon_id"),
            per_job=per_job,
        ))

    # Overlap (always species-level for biological meaning)
    all_sets = list(per_job_taxa_names.values())
    shared = set.intersection(*all_sets) if all_sets else set()
    unique_per_job: dict[str, list[str]] = {}
    for jid in job_ids:
        others = set.union(*(s for k, s in per_job_taxa_names.items() if k != jid)) if len(per_job_taxa_names) > 1 else set()
        unique_per_job[jid] = sorted(per_job_taxa_names.get(jid, set()) - others)

    return CompareResponse(
        rank=rank,
        job_summaries=summaries,
        merged_taxa=merged[:limit],
        stacked_compositions=stacked,
        overlap=CompareOverlap(
            shared_species=sorted(shared),
            unique_per_job=unique_per_job,
            shared_count=len(shared),
            unique_counts={jid: len(v) for jid, v in unique_per_job.items()},
        ),
    )
