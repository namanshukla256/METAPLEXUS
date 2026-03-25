from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.enums import FileRole
from app.db.models import Job, JobFile
from app.services.docker_runtime import run_container_job
from app.services.runtime_config import get_job_runtime_config


def build_esviritu_command(
    settings: Settings,
    job: Job,
    read_files: list[JobFile],
) -> tuple[str, list[str], dict[str, dict[str, str]], dict[str, str]]:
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
        "EsViritu",
        "-r",
        f"/input/{read_1.stored_name}",
    ]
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
    volumes = {
        str(input_dir): {"bind": "/input", "mode": "ro"},
        str(output_dir): {"bind": "/output", "mode": "rw"},
        str(esviritu_db): {"bind": "/db", "mode": "ro"},
    }
    environment = {"ESVIRITU_DB": "/db"}
    return settings.esviritu_image, command, volumes, environment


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
    image, command, volumes, environment = build_esviritu_command(settings, job, read_files)
    runtime_config = get_job_runtime_config(job, settings)
    esviritu_output_dir = Path(job.output_dir) / "esviritu"
    esviritu_output_dir.mkdir(parents=True, exist_ok=True)

    def _on_started(pid: int | None) -> None:
        job.worker_pid = pid
        session.add(job)
        session.commit()

    run_container_job(
        session=session,
        job=job,
        settings=settings,
        log_path=log_path,
        image=image,
        command=command,
        volumes=volumes,
        description="EsViritu",
        platform=settings.esviritu_platform,
        environment=environment,
        cpu_cores=runtime_config.cpu_cores,
        memory_gb=runtime_config.memory_gb,
        error_label="EsViritu",
        cancel_message="Running EsViritu process was canceled.",
        on_started=_on_started,
    )

    return esviritu_output_dir
