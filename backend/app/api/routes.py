from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.enums import JobStatus
from app.core.errors import ApiError
from app.schemas.dashboard import DashboardResponse
from app.schemas.databases import DatabaseListResponse
from app.schemas.health import HealthResponse
from app.schemas.jobs import ArtifactResponse, JobDetailResponse, JobListResponse, JobMutationResponse
from app.schemas.batch import BatchCreateResponse, BatchSampleEntry
from app.schemas.compare import CompareResponse
from app.schemas.results import ResultsSummaryResponse, ResultsTableResponse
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
) -> DashboardResponse:
    return get_dashboard(session, settings)


@router.get("/databases", response_model=DatabaseListResponse)
def databases(settings: Settings = Depends(get_app_settings)) -> DatabaseListResponse:
    return list_available_databases(settings)


@router.get("/jobs", response_model=JobListResponse)
def jobs_list(
    status: JobStatus | None = Query(default=None),
    search: str | None = Query(default=None),
    session: Session = Depends(get_db),
) -> JobListResponse:
    return list_jobs(session, status, search)


@router.post("/jobs", response_model=JobDetailResponse, status_code=201)
def jobs_create(
    sample_name: str = Form(...),
    sample_type: str = Form(...),
    host_label: str = Form(...),
    notes: str | None = Form(default=None),
    database_key: str = Form(default=""),
    analysis_tools: str = Form(default="kraken2"),
    read_1: UploadFile = File(...),
    read_2: UploadFile | None = File(default=None),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> JobDetailResponse:
    tools_list = [t.strip() for t in analysis_tools.split(",") if t.strip()]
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
    )
    return build_job_detail(job)


@router.post("/jobs/batch", response_model=BatchCreateResponse, status_code=201)
def jobs_batch_create(
    files: list[UploadFile] = File(...),
    samples_json: str = Form(...),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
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
def jobs_detail(job_id: str, session: Session = Depends(get_db)) -> JobDetailResponse:
    return build_job_detail(get_job_or_404(session, job_id))


@router.post("/jobs/{job_id}/cancel", response_model=JobMutationResponse)
def jobs_cancel(job_id: str, session: Session = Depends(get_db)) -> JobMutationResponse:
    return cancel_job(session, job_id)


@router.post("/jobs/{job_id}/retry", response_model=JobMutationResponse)
def jobs_retry(job_id: str, session: Session = Depends(get_db)) -> JobMutationResponse:
    return retry_job(session, job_id)


@router.delete("/jobs/{job_id}", response_model=JobMutationResponse)
def jobs_delete(job_id: str, session: Session = Depends(get_db)) -> JobMutationResponse:
    return delete_job(session, job_id)


@router.get("/jobs/{job_id}/artifacts", response_model=list[ArtifactResponse])
def jobs_artifacts(job_id: str, session: Session = Depends(get_db)) -> list[ArtifactResponse]:
    return get_artifacts(session, job_id)


@router.get("/jobs/{job_id}/artifacts/{artifact_id}/download")
def jobs_artifact_download(
    job_id: str,
    artifact_id: int,
    session: Session = Depends(get_db),
):
    return get_artifact_download(session, job_id, artifact_id)


@router.get("/results/{job_id}", response_model=ResultsSummaryResponse)
def results_summary(job_id: str, session: Session = Depends(get_db)) -> ResultsSummaryResponse:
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
) -> ResultsTableResponse:
    return get_results_table(session, job_id, search=search, rank=rank, page=page, page_size=page_size, tool_source=tool)


@router.get("/compare", response_model=CompareResponse)
def compare_samples(
    job_ids: str = Query(..., description="Comma-separated job IDs"),
    rank: str = Query(default="species"),
    min_percent: float = Query(default=0.0, ge=0.0, le=100.0),
    limit: int = Query(default=20, ge=5, le=50),
    session: Session = Depends(get_db),
) -> CompareResponse:
    ids = [jid.strip() for jid in job_ids.split(",") if jid.strip()]
    if len(ids) < 2:
        raise ApiError(status_code=400, code="too_few_jobs", message="At least 2 job IDs required for comparison.")
    if len(ids) > 5:
        raise ApiError(status_code=400, code="too_many_jobs", message="Maximum 5 jobs for comparison.")
    return get_comparison(session, ids, rank=rank, min_percent=min_percent, limit=limit)
