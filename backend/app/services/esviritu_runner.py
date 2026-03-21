from __future__ import annotations

import subprocess
import time
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError, JobCanceledError
from app.core.enums import FileRole
from app.db.models import Job, JobFile


def build_esviritu_command(
    settings: Settings,
    job: Job,
    read_files: list[JobFile],
) -> list[str]:
    input_dir = Path(job.original_input_dir).resolve()
    output_dir = Path(job.output_dir).resolve()
    esviritu_db = settings.resolve_esviritu_db()
    if esviritu_db is None:
        raise ApiError(
            status_code=400,
            code="esviritu_db_not_found",
            message="EsViritu database is not configured or does not exist.",
            details={"esviritu_db_path": str(settings.esviritu_db_path)},
        )

    reads_by_role = {read.role.value: read for read in read_files}
    read_1 = reads_by_role.get(FileRole.READ_1.value)
    read_2 = reads_by_role.get(FileRole.READ_2.value)
    if read_1 is None:
        raise ApiError(
            status_code=500,
            code="job_file_missing",
            message="The job is missing its primary FASTQ input.",
        )

    paired = read_2 is not None

    command = [
        "docker",
        "run",
        "--rm",
    ]
    if settings.esviritu_platform:
        command.extend(["--platform", settings.esviritu_platform])
    command.extend(
        [
            "-v",
            f"{input_dir}:/input:ro",
            "-v",
            f"{output_dir}:/output",
            "-v",
            f"{esviritu_db}:/db:ro",
            "-e",
            "ESVIRITU_DB=/db",
            settings.esviritu_image,
            "EsViritu",
            "-r",
            f"/input/{read_1.stored_name}",
        ]
    )
    if paired:
        command.append(f"/input/{read_2.stored_name}")
    command.extend(
        [
            "-s",
            job.sample_name,
            "-o",
            "/output/esviritu",
            "-p",
            "paired" if paired else "unpaired",
        ]
    )
    return command


def run_esviritu_job(
    session: Session,
    job: Job,
    settings: Settings,
    log_path: Path,
) -> Path:
    read_files = [
        job_file
        for job_file in job.files
        if job_file.role in {FileRole.READ_1, FileRole.READ_2}
    ]
    command = build_esviritu_command(settings, job, read_files)
    esviritu_output_dir = Path(job.output_dir) / "esviritu"
    esviritu_output_dir.mkdir(parents=True, exist_ok=True)

    with log_path.open("w", encoding="utf-8") as log_handle:
        log_handle.write("Executing EsViritu via Docker\n")
        log_handle.write(" ".join(command) + "\n\n")
        process = subprocess.Popen(
            command,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            text=True,
        )
        job.worker_pid = process.pid
        session.add(job)
        session.commit()

        while True:
            return_code = process.poll()
            if return_code is not None:
                break
            session.expire_all()
            cancel_requested_at = session.execute(
                select(Job.cancel_requested_at).where(Job.id == job.id)
            ).scalar_one()
            if cancel_requested_at is not None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                raise JobCanceledError("Running EsViritu process was canceled.")
            time.sleep(settings.worker_heartbeat_seconds)

        if return_code != 0:
            raise ApiError(
                status_code=500,
                code="runner_failed",
                message=f"EsViritu exited with code {return_code}.",
                details={"job_id": job.id, "log_path": str(log_path)},
            )

    return esviritu_output_dir
