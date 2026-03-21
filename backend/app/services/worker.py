from __future__ import annotations

import time
from pathlib import Path

from sqlalchemy import select, update

from app.core.config import Settings
from app.core.database import SessionLocal
from app.core.errors import JobCanceledError
from app.core.enums import AnalysisTool, JobStatus, RunnerMode, StepName, StepStatus
from app.db.models import Job
from app.services.esviritu_parser import parse_esviritu_report, write_esviritu_derived_payloads
from app.services.esviritu_runner import run_esviritu_job
from app.services.jobs import (
    get_job_or_404,
    publish_esviritu_output,
    publish_parse_output,
    set_step_status,
    utc_now,
)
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


def _skip_remaining_steps(job: Job, current_step: StepName, tools: list[str], now, reason: str) -> None:
    """Mark all steps after current_step as SKIPPED."""
    all_steps = [StepName.KRAKEN2, StepName.PARSE, StepName.ESVIRITU, StepName.PARSE_ESVIRITU, StepName.PUBLISH]
    active_steps = set()
    if AnalysisTool.KRAKEN2.value in tools:
        active_steps.update({StepName.KRAKEN2, StepName.PARSE})
    if AnalysisTool.ESVIRITU.value in tools:
        active_steps.update({StepName.ESVIRITU, StepName.PARSE_ESVIRITU})
    active_steps.add(StepName.PUBLISH)

    found_current = False
    for step in all_steps:
        if step == current_step:
            found_current = True
            continue
        if found_current and step in active_steps:
            set_step_status(
                job,
                step,
                status=StepStatus.SKIPPED,
                message=reason,
                completed_at=now,
            )


def process_single_job(settings: Settings) -> bool:
    job_id = claim_next_job()
    if job_id is None:
        return False
    with SessionLocal() as session:
        job = get_job_or_404(session, job_id)
        tools = job.analysis_tools or [AnalysisTool.KRAKEN2.value]
        has_kraken2 = AnalysisTool.KRAKEN2.value in tools
        has_esviritu = AnalysisTool.ESVIRITU.value in tools

        current_step = StepName.KRAKEN2 if has_kraken2 else StepName.ESVIRITU
        kraken2_report_path = None
        kraken2_output_path = None
        kraken2_log_path = Path(job.log_dir) / "kraken2.log"
        esviritu_output_dir = None
        esviritu_log_path = Path(job.log_dir) / "esviritu.log"

        try:
            # ── Phase 1: Run analysis tools ─────────────────────────
            if has_kraken2:
                current_step = StepName.KRAKEN2
                set_step_status(
                    job,
                    StepName.KRAKEN2,
                    status=StepStatus.RUNNING,
                    message="Kraken2 runner started.",
                    log_path=str(kraken2_log_path),
                    started_at=utc_now(),
                )
                session.add(job)
                session.commit()
                if job.runner_mode == RunnerMode.MOCK:
                    kraken2_report_path, kraken2_output_path = run_mock_job(job, settings, kraken2_log_path)
                else:
                    kraken2_report_path, kraken2_output_path = run_kraken2_job(
                        session, job, settings, kraken2_log_path
                    )
                set_step_status(
                    job,
                    StepName.KRAKEN2,
                    status=StepStatus.COMPLETE,
                    message="Kraken2 runner completed successfully.",
                    completed_at=utc_now(),
                )
                session.add(job)
                session.commit()

            if has_esviritu:
                current_step = StepName.ESVIRITU
                set_step_status(
                    job,
                    StepName.ESVIRITU,
                    status=StepStatus.RUNNING,
                    message="EsViritu runner started.",
                    log_path=str(esviritu_log_path),
                    started_at=utc_now(),
                )
                session.add(job)
                session.commit()
                esviritu_output_dir = run_esviritu_job(session, job, settings, esviritu_log_path)
                set_step_status(
                    job,
                    StepName.ESVIRITU,
                    status=StepStatus.COMPLETE,
                    message="EsViritu runner completed successfully.",
                    completed_at=utc_now(),
                )
                session.add(job)
                session.commit()

            # ── Phase 2: Parse results ──────────────────────────────
            job.status = JobStatus.PARSING
            session.add(job)
            session.commit()

            kraken2_parse_output = None
            kraken2_derived_paths = None
            if has_kraken2 and kraken2_report_path:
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
                kraken2_parse_output = parse_report(kraken2_report_path)
                kraken2_derived_paths = write_derived_payloads(Path(job.output_dir), kraken2_parse_output)
                set_step_status(
                    job,
                    StepName.PARSE,
                    status=StepStatus.COMPLETE,
                    message="Parsed normalized taxonomy output.",
                    completed_at=utc_now(),
                )
                session.add(job)
                session.commit()

            esviritu_parse_output = None
            esviritu_derived_paths = None
            if has_esviritu and esviritu_output_dir:
                current_step = StepName.PARSE_ESVIRITU
                set_step_status(
                    job,
                    StepName.PARSE_ESVIRITU,
                    status=StepStatus.RUNNING,
                    message="Parsing EsViritu report.",
                    started_at=utc_now(),
                )
                session.add(job)
                session.commit()
                esviritu_parse_output = parse_esviritu_report(esviritu_output_dir, job.sample_name)
                esviritu_derived_paths = write_esviritu_derived_payloads(
                    esviritu_output_dir, esviritu_parse_output
                )
                set_step_status(
                    job,
                    StepName.PARSE_ESVIRITU,
                    status=StepStatus.COMPLETE,
                    message="Parsed EsViritu virus detection output.",
                    completed_at=utc_now(),
                )
                session.add(job)
                session.commit()

            # ── Phase 3: Publish ────────────────────────────────────
            current_step = StepName.PUBLISH
            set_step_status(
                job,
                StepName.PUBLISH,
                status=StepStatus.RUNNING,
                message="Publishing parsed results.",
                started_at=utc_now(),
            )

            if kraken2_parse_output and kraken2_derived_paths:
                publish_parse_output(
                    session,
                    job=job,
                    parse_output=kraken2_parse_output,
                    report_path=kraken2_report_path,
                    output_path=kraken2_output_path,
                    log_path=kraken2_log_path,
                    derived_paths=kraken2_derived_paths,
                    tool_source=AnalysisTool.KRAKEN2.value,
                )

            if esviritu_parse_output and esviritu_derived_paths:
                publish_esviritu_output(
                    session,
                    job=job,
                    parse_output=esviritu_parse_output,
                    log_path=esviritu_log_path,
                    derived_paths=esviritu_derived_paths,
                    esviritu_output_dir=esviritu_output_dir,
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
            _skip_remaining_steps(job, current_step, tools, now, "Skipped because the job was canceled.")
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
            _skip_remaining_steps(job, current_step, tools, now, f"Skipped due to failure in {current_step.value}.")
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
