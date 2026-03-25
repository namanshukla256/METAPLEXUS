from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.enums import JobStatus
from app.core.errors import ApiError
from app.db.models import User
from app.schemas.dashboard import DashboardResponse
from app.schemas.databases import DatabaseListResponse
from app.schemas.health import HealthResponse
from app.schemas.jobs import ArtifactResponse, JobDetailResponse, JobListResponse, JobMutationResponse
from app.schemas.batch import BatchCreateResponse, BatchSampleEntry
from app.schemas.compare import CompareResponse
from app.schemas.results import ResultsSummaryResponse, ResultsTableResponse
from app.schemas.runtime import RuntimeOptionsResponse
from app.services.jobs import (
    build_job_detail,
    cancel_job,
    create_batch_jobs,
    create_job,
    delete_job,
    get_comparison,
    get_dashboard,
    get_artifact_download,
    get_artifacts,
    get_job_or_404,
    get_results_summary,
    get_results_table,
    list_available_databases,
    list_jobs,
    retry_job,
)
from app.services.runtime_config import get_runtime_options, parse_runtime_config_json


router = APIRouter(prefix="/api/v1")


def get_app_settings() -> Settings:
    return get_settings()


@router.get("/health", response_model=HealthResponse)
def health(
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> HealthResponse:
    session.execute(text("SELECT 1"))
    esviritu_db = settings.resolve_esviritu_db()
    return HealthResponse(
        status="ok",
        database_ok=True,
        runner_mode=settings.runner_mode.value,
        data_dir=str(settings.data_dir.resolve()),
        database_url=settings.database_url,
        kraken2_db_root=str(settings.kraken2_db_root.resolve()),
        esviritu_db_path=str(settings.esviritu_db_path) if settings.esviritu_db_path else None,
        esviritu_available=esviritu_db is not None,
        esviritu_image=settings.esviritu_image,
    )


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    _user: User = Depends(get_current_user),
) -> DashboardResponse:
    return get_dashboard(session, settings)


@router.get("/databases", response_model=DatabaseListResponse)
def databases(settings: Settings = Depends(get_app_settings), _user: User = Depends(get_current_user)) -> DatabaseListResponse:
    return list_available_databases(settings)


@router.get("/runtime-options", response_model=RuntimeOptionsResponse)
def runtime_options(settings: Settings = Depends(get_app_settings), _user: User = Depends(get_current_user)) -> RuntimeOptionsResponse:
    return get_runtime_options(settings)


@router.get("/jobs", response_model=JobListResponse)
def jobs_list(
    status: JobStatus | None = Query(default=None),
    search: str | None = Query(default=None),
    project_id: int | None = Query(default=None),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    _user: User = Depends(get_current_user),
) -> JobListResponse:
    return list_jobs(session, status, search, settings, project_id=project_id)


@router.post("/jobs", response_model=JobDetailResponse, status_code=201)
def jobs_create(
    sample_name: str = Form(...),
    sample_type: str = Form(...),
    host_label: str = Form(...),
    notes: str | None = Form(default=None),
    database_key: str = Form(default=""),
    analysis_tools: str = Form(default="kraken2"),
    runtime_config_json: str | None = Form(default=None),
    input_type: str | None = Form(default=None),
    project_id: int | None = Form(default=None),
    read_1: UploadFile = File(...),
    read_2: UploadFile | None = File(default=None),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    user: User = Depends(get_current_user),
) -> JobDetailResponse:
    tools_list = [t.strip() for t in analysis_tools.split(",") if t.strip()]
    runtime_config = parse_runtime_config_json(runtime_config_json)
    job = create_job(
        session,
        settings,
        sample_name=sample_name,
        sample_type=sample_type,
        host_label=host_label,
        notes=notes,
        database_key=database_key,
        read_1=read_1,
        read_2=read_2,
        analysis_tools=tools_list,
        runtime_config=runtime_config,
        input_type_override=input_type,
        user_id=user.id,
        project_id=project_id,
    )
    return build_job_detail(job, settings)


@router.post("/jobs/batch", response_model=BatchCreateResponse, status_code=201)
def jobs_batch_create(
    files: list[UploadFile] = File(...),
    samples_json: str = Form(...),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    user: User = Depends(get_current_user),
) -> BatchCreateResponse:
    import json as _json
    try:
        raw = _json.loads(samples_json)
    except _json.JSONDecodeError:
        raise ApiError(status_code=400, code="invalid_json", message="samples_json is not valid JSON.")
    samples = [BatchSampleEntry.model_validate(s).model_dump() for s in raw]
    result = create_batch_jobs(session, settings, files=files, samples=samples)
    return BatchCreateResponse(**result)


@router.get("/jobs/{job_id}", response_model=JobDetailResponse)
def jobs_detail(
    job_id: str,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    _user: User = Depends(get_current_user),
) -> JobDetailResponse:
    return build_job_detail(get_job_or_404(session, job_id), settings)


@router.post("/jobs/{job_id}/cancel", response_model=JobMutationResponse)
def jobs_cancel(job_id: str, session: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> JobMutationResponse:
    return cancel_job(session, job_id)


@router.post("/jobs/{job_id}/retry", response_model=JobMutationResponse)
def jobs_retry(job_id: str, session: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> JobMutationResponse:
    return retry_job(session, job_id)


@router.delete("/jobs/{job_id}", response_model=JobMutationResponse)
def jobs_delete(job_id: str, session: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> JobMutationResponse:
    return delete_job(session, job_id)


@router.get("/jobs/{job_id}/artifacts", response_model=list[ArtifactResponse])
def jobs_artifacts(job_id: str, session: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> list[ArtifactResponse]:
    return get_artifacts(session, job_id)


@router.get("/jobs/{job_id}/artifacts/{artifact_id}/download")
def jobs_artifact_download(
    job_id: str,
    artifact_id: int,
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return get_artifact_download(session, job_id, artifact_id)


@router.get("/jobs/{job_id}/esviritu-download")
def esviritu_download_zip(
    job_id: str,
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Download all EsViritu output files as a single ZIP archive."""
    import io
    import zipfile
    from fastapi.responses import StreamingResponse
    job = get_job_or_404(session, job_id)
    esv_dir = Path(job.output_dir).resolve() / "esviritu"
    if not esv_dir.exists():
        raise ApiError(status_code=404, code="no_esviritu_output", message="No EsViritu output found for this job.")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fpath in sorted(esv_dir.rglob("*")):
            if fpath.is_file():
                arcname = fpath.relative_to(esv_dir)
                zf.write(fpath, arcname)
    buf.seek(0)
    filename = f"{job.sample_name}_esviritu_results.zip"
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/jobs/{job_id}/esviritu-report")
def esviritu_html_report(
    job_id: str,
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Serve the EsViritu interactive HTML report for iframe embedding."""
    from fastapi.responses import HTMLResponse
    job = get_job_or_404(session, job_id)
    output_dir = Path(job.output_dir) / "esviritu"
    # Try known HTML report patterns
    for pattern in [
        f"{job.sample_name}_EsViritu_reactable.html",
        f"{job.sample_name}.batch_detected_viruses.html",
    ]:
        html_path = output_dir / pattern
        if html_path.exists():
            content = html_path.read_text(encoding="utf-8")
            # Rewrite relative asset paths to use the API endpoint
            files_dir = f"{job.sample_name}_EsViritu_reactable_files"
            api_base = f"/api/v1/jobs/{job_id}/esviritu-report-files"
            content = content.replace(f"{files_dir}/", f"{api_base}/")
            return HTMLResponse(content=content)
    raise ApiError(status_code=404, code="report_not_found", message="EsViritu HTML report not found for this job.")


@router.get("/jobs/{job_id}/esviritu-report-files/{file_path:path}")
def esviritu_report_static(
    job_id: str,
    file_path: str,
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Serve static assets referenced by the EsViritu HTML report (CSS, JS, etc.)."""
    from fastapi.responses import FileResponse as StaticFileResponse
    job = get_job_or_404(session, job_id)
    output_dir = Path(job.output_dir).resolve() / "esviritu"
    # Find the _files directory
    target = (output_dir / f"{job.sample_name}_EsViritu_reactable_files" / file_path).resolve()
    if not target.exists() or output_dir not in target.parents:
        raise ApiError(status_code=404, code="file_not_found", message="Report asset not found.")
    import mimetypes
    mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    return StaticFileResponse(path=target, media_type=mime)


@router.get("/results/{job_id}", response_model=ResultsSummaryResponse)
def results_summary(job_id: str, session: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> ResultsSummaryResponse:
    return get_results_summary(session, job_id)


@router.get("/results/{job_id}/table", response_model=ResultsTableResponse)
def results_table(
    job_id: str,
    search: str | None = Query(default=None),
    rank: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
    tool: str = Query(default="kraken2"),
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ResultsTableResponse:
    return get_results_table(session, job_id, search=search, rank=rank, page=page, page_size=page_size, tool_source=tool)


@router.get("/compare", response_model=CompareResponse)
def compare_samples(
    job_ids: str = Query(..., description="Comma-separated job IDs"),
    rank: str = Query(default="species"),
    min_percent: float = Query(default=0.0, ge=0.0, le=100.0),
    limit: int = Query(default=20, ge=5, le=50),
    session: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> CompareResponse:
    ids = [jid.strip() for jid in job_ids.split(",") if jid.strip()]
    if len(ids) < 2:
        raise ApiError(status_code=400, code="too_few_jobs", message="At least 2 job IDs required for comparison.")
    if len(ids) > 5:
        raise ApiError(status_code=400, code="too_many_jobs", message="Maximum 5 jobs for comparison.")
    return get_comparison(session, ids, rank=rank, min_percent=min_percent, limit=limit)
