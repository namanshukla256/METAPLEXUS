from __future__ import annotations

import time
from pathlib import Path

from sqlalchemy import select, update

from app.core.config import Settings
from app.core.database import SessionLocal
from app.core.errors import JobCanceledError
from app.core.enums import JobStatus, RunnerMode, StepName, StepStatus
from app.db.models import Job
from app.services.jobs import get_job_or_404, publish_parse_output, set_step_status, utc_now
from app.services.parser import parse_report, write_derived_payloads
from app.services.runner import run_kraken2_job, run_mock_job


def claim_next_job() -> str | None:
    with SessionLocal() as session:
        candidate_id = session.execute(
            select(Job.id)
            .where(Job.status == JobStatus.QUEUED)
            .order_by(Job.queued_at.asc(), Job.created_at.asc())
            .limit(1)
        ).scalar_one_or_none()
        if candidate_id is None:
            return None
        now = utc_now()
        result = session.execute(
            update(Job)
            .where(Job.id == candidate_id, Job.status == JobStatus.QUEUED)
            .values(
                status=JobStatus.RUNNING,
                started_at=now,
                updated_at=now,
                error_message=None,
            )
        )
        if result.rowcount != 1:
            session.rollback()
            return None
        session.commit()
        return candidate_id


def process_single_job(settings: Settings) -> bool:
    job_id = claim_next_job()
    if job_id is None:
        return False
    with SessionLocal() as session:
        job = get_job_or_404(session, job_id)
        log_path = Path(job.log_dir) / "kraken2.log"
        current_step = StepName.KRAKEN2
        try:
            set_step_status(
                job,
                StepName.KRAKEN2,
                status=StepStatus.RUNNING,
                message="Runner started.",
                log_path=str(log_path),
                started_at=utc_now(),
            )
            session.add(job)
            session.commit()
            if job.runner_mode == RunnerMode.MOCK:
                report_path, output_path = run_mock_job(job, settings, log_path)
            else:
                report_path, output_path = run_kraken2_job(session, job, settings, log_path)
            set_step_status(
                job,
                StepName.KRAKEN2,
                status=StepStatus.COMPLETE,
                message="Runner completed successfully.",
                completed_at=utc_now(),
            )
            job.status = JobStatus.PARSING
            current_step = StepName.PARSE
            set_step_status(
                job,
                StepName.PARSE,
                status=StepStatus.RUNNING,
                message="Parsing Kraken2 report.",
                started_at=utc_now(),
            )
            session.add(job)
            session.commit()
            parse_output = parse_report(report_path)
            derived_paths = write_derived_payloads(Path(job.output_dir), parse_output)
            set_step_status(
                job,
                StepName.PARSE,
                status=StepStatus.COMPLETE,
                message="Parsed normalized taxonomy output.",
                completed_at=utc_now(),
            )
            current_step = StepName.PUBLISH
            set_step_status(
                job,
                StepName.PUBLISH,
                status=StepStatus.RUNNING,
                message="Publishing parsed results.",
                started_at=utc_now(),
            )
            publish_parse_output(
                session,
                job=job,
                parse_output=parse_output,
                report_path=report_path,
                output_path=output_path,
                log_path=log_path,
                derived_paths=derived_paths,
            )
            now = utc_now()
            set_step_status(
                job,
                StepName.PUBLISH,
                status=StepStatus.COMPLETE,
                message="Published results and artifacts.",
                completed_at=now,
            )
            job.status = JobStatus.COMPLETE
            job.completed_at = now
            job.worker_pid = None
            job.cancel_requested_at = None
            job.error_message = None
            session.add(job)
            session.commit()
        except JobCanceledError:
            now = utc_now()
            set_step_status(
                job,
                current_step,
                status=StepStatus.FAILED,
                message="Canceled by user.",
                completed_at=now,
            )
            if current_step != StepName.PARSE:
                set_step_status(
                    job,
                    StepName.PARSE,
                    status=StepStatus.SKIPPED,
                    message="Skipped because the job was canceled.",
                    completed_at=now,
                )
            if current_step != StepName.PUBLISH:
                set_step_status(
                    job,
                    StepName.PUBLISH,
                    status=StepStatus.SKIPPED,
                    message="Skipped because the job was canceled.",
                    completed_at=now,
                )
            job.status = JobStatus.CANCELED
            job.completed_at = now
            job.worker_pid = None
            job.error_message = "Canceled by user."
            session.add(job)
            session.commit()
        except Exception as exc:
            now = utc_now()
            set_step_status(
                job,
                current_step,
                status=StepStatus.FAILED,
                message=str(exc),
                completed_at=now,
            )
            if current_step == StepName.KRAKEN2:
                set_step_status(
                    job,
                    StepName.PARSE,
                    status=StepStatus.SKIPPED,
                    message="Skipped because the runner failed.",
                    completed_at=now,
                )
                set_step_status(
                    job,
                    StepName.PUBLISH,
                    status=StepStatus.SKIPPED,
                    message="Skipped because parsing did not finish.",
                    completed_at=now,
                )
            elif current_step == StepName.PARSE:
                set_step_status(
                    job,
                    StepName.PUBLISH,
                    status=StepStatus.SKIPPED,
                    message="Skipped because parsing failed.",
                    completed_at=now,
                )
            job.status = JobStatus.FAILED
            job.completed_at = now
            job.worker_pid = None
            job.error_message = str(exc)
            session.add(job)
            session.commit()
        return True


def run_worker_loop(settings: Settings, once: bool = False) -> None:
    while True:
        processed = process_single_job(settings)
        if once:
            return
        if not processed:
            time.sleep(settings.worker_idle_sleep_seconds)
