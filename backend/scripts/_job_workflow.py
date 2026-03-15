from __future__ import annotations

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

CURRENT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = CURRENT_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal, init_db
from app.core.enums import JobStatus, RunnerMode, StepName, StepStatus
from app.db.models import Job
from app.services.jobs import create_job, get_job_or_404, set_step_status, utc_now
from app.services.paths import ensure_global_paths
from app.services.worker import process_single_job

FIXTURE_DATABASE_KEY = "mock_fixture_db"
FIXTURE_NOTE_PREFIX = "[seed:"
QA_NOTE_PREFIX = "[qa]"
FIXTURE_READ_1_NAME = "fixture_seed_R1.fastq"
FIXTURE_READ_2_NAME = "fixture_seed_R2.fastq"


def get_runtime_settings(runner_mode: RunnerMode) -> Settings:
    return get_settings().model_copy(update={"runner_mode": runner_mode})


def setup_workspace(settings: Settings) -> None:
    ensure_global_paths(settings)
    init_db()


def ensure_placeholder_database(settings: Settings, database_key: str = FIXTURE_DATABASE_KEY) -> Path:
    database_dir = settings.resolve_database_root(database_key)
    database_dir.mkdir(parents=True, exist_ok=True)
    for marker in ("hash.k2d", "opts.k2d", "taxo.k2d"):
        marker_path = database_dir / marker
        if not marker_path.exists():
            marker_path.write_text("fixture marker\n", encoding="utf-8")
    return database_dir


def ensure_fixture_fastq_pair(settings: Settings) -> tuple[Path, Path]:
    fixture_dir = settings.data_dir / "fixtures" / "mock_seed"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    read_1_path = fixture_dir / FIXTURE_READ_1_NAME
    read_2_path = fixture_dir / FIXTURE_READ_2_NAME
    if not read_1_path.exists():
        read_1_path.write_text(
            "@fixture_read_1/1\n"
            "ACGTACGTACGT\n"
            "+\n"
            "FFFFFFFFFFFF\n"
            "@fixture_read_2/1\n"
            "TGCATGCATGCA\n"
            "+\n"
            "FFFFFFFFFFFF\n",
            encoding="utf-8",
        )
    if not read_2_path.exists():
        read_2_path.write_text(
            "@fixture_read_1/2\n"
            "TGCATGCATGCA\n"
            "+\n"
            "FFFFFFFFFFFF\n"
            "@fixture_read_2/2\n"
            "ACGTACGTACGT\n"
            "+\n"
            "FFFFFFFFFFFF\n",
            encoding="utf-8",
        )
    return read_1_path, read_2_path


def submit_job_from_paths(
    *,
    settings: Settings,
    sample_name: str,
    sample_type: str,
    host_label: str,
    notes: str | None,
    database_key: str,
    read_1_path: Path,
    read_2_path: Path | None = None,
) -> str:
    with SessionLocal() as session:
        with read_1_path.open("rb") as read_1_handle:
            read_1_upload = SimpleNamespace(filename=read_1_path.name, file=read_1_handle)
            if read_2_path is None:
                job = create_job(
                    session,
                    settings,
                    sample_name=sample_name,
                    sample_type=sample_type,
                    host_label=host_label,
                    notes=notes,
                    database_key=database_key,
                    read_1=read_1_upload,
                    read_2=None,
                )
                return job.id
            with read_2_path.open("rb") as read_2_handle:
                read_2_upload = SimpleNamespace(filename=read_2_path.name, file=read_2_handle)
                job = create_job(
                    session,
                    settings,
                    sample_name=sample_name,
                    sample_type=sample_type,
                    host_label=host_label,
                    notes=notes,
                    database_key=database_key,
                    read_1=read_1_upload,
                    read_2=read_2_upload,
                )
                return job.id


def fetch_job(job_id: str) -> Job:
    with SessionLocal() as session:
        statement = (
            select(Job)
            .where(Job.id == job_id)
            .options(
                selectinload(Job.files),
                selectinload(Job.steps),
                selectinload(Job.result),
                selectinload(Job.artifacts),
                selectinload(Job.taxa),
            )
        )
        job = session.execute(statement).scalar_one_or_none()
        if job is None:
            raise RuntimeError(f"Job '{job_id}' was not found.")
        return job


def process_job(job_id: str, settings: Settings) -> Job:
    while True:
        job = fetch_job(job_id)
        if job.status != JobStatus.QUEUED:
            return job
        processed = process_single_job(settings)
        if not processed:
            raise RuntimeError(f"Expected job '{job_id}' to be processed, but the worker found no queued jobs.")


def mark_job_running(job_id: str, message: str) -> Job:
    with SessionLocal() as session:
        job = get_job_or_404(session, job_id)
        now = utc_now()
        log_path = Path(job.log_dir) / "kraken2.log"
        log_path.write_text(
            "\n".join(
                [
                    "MetaPlexus fixture status: running",
                    f"job_id={job.id}",
                    message,
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        job.status = JobStatus.RUNNING
        job.started_at = now
        job.error_message = None
        set_step_status(
            job,
            StepName.KRAKEN2,
            status=StepStatus.RUNNING,
            message=message,
            log_path=str(log_path),
            started_at=now,
            completed_at=None,
        )
        session.add(job)
        session.commit()
        job_id = job.id
    return fetch_job(job_id)


def mark_job_failed(job_id: str, error_message: str) -> Job:
    with SessionLocal() as session:
        job = get_job_or_404(session, job_id)
        now = utc_now()
        log_path = Path(job.log_dir) / "kraken2.log"
        log_path.write_text(
            "\n".join(
                [
                    "MetaPlexus fixture status: failed",
                    f"job_id={job.id}",
                    error_message,
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        job.status = JobStatus.FAILED
        job.started_at = now
        job.completed_at = now
        job.error_message = error_message
        set_step_status(
            job,
            StepName.KRAKEN2,
            status=StepStatus.FAILED,
            message=error_message,
            log_path=str(log_path),
            started_at=now,
            completed_at=now,
        )
        set_step_status(
            job,
            StepName.PARSE,
            status=StepStatus.SKIPPED,
            message="Skipped because the fixture job failed.",
            completed_at=now,
        )
        set_step_status(
            job,
            StepName.PUBLISH,
            status=StepStatus.SKIPPED,
            message="Skipped because the fixture job failed.",
            completed_at=now,
        )
        session.add(job)
        session.commit()
        job_id = job.id
    return fetch_job(job_id)


def delete_jobs_with_note_prefix(note_prefix: str) -> int:
    with SessionLocal() as session:
        jobs = session.execute(select(Job).where(Job.notes.is_not(None), Job.notes.like(f"{note_prefix}%"))).scalars().all()
        removed = 0
        for job in jobs:
            for directory in {Path(job.original_input_dir).parent, Path(job.output_dir), Path(job.log_dir)}:
                if directory.exists():
                    shutil.rmtree(directory.parent if directory.name in {"input", "output", "logs"} else directory, ignore_errors=True)
            session.delete(job)
            removed += 1
        session.commit()
        return removed


def job_summary(job: Job) -> dict[str, object]:
    artifact_count = len(job.artifacts)
    taxa_count = len(job.taxa)
    total_reads = job.result.total_reads if job.result is not None else None
    classified_percent = job.result.classified_percent if job.result is not None else None
    return {
        "id": job.id,
        "sample_name": job.sample_name,
        "status": job.status.value,
        "artifacts": artifact_count,
        "taxa_rows": taxa_count,
        "total_reads": total_reads,
        "classified_percent": classified_percent,
    }
