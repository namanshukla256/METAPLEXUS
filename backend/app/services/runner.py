from __future__ import annotations

import random
import subprocess
import time
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError, JobCanceledError
from app.core.enums import FileRole
from app.db.models import Job, JobFile


def build_kraken2_command(settings: Settings, job: Job, read_files: list[JobFile]) -> list[str]:
    input_dir = Path(job.original_input_dir).resolve()
    output_dir = Path(job.output_dir).resolve()
    db_root = settings.kraken2_db_root.resolve()
    database_path = settings.resolve_database_root(job.database_key)
    if not database_path.exists():
        raise ApiError(
            status_code=400,
            code="database_not_found",
            message=f"Configured database '{job.database_key}' does not exist.",
            details={"database_key": job.database_key, "path": str(database_path)},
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
    command = [
        "docker",
        "run",
        "--rm",
    ]
    if settings.kraken2_platform:
        command.extend(["--platform", settings.kraken2_platform])
    command.extend(
        [
        "-v",
        f"{input_dir}:/input:ro",
        "-v",
        f"{output_dir}:/output",
        "-v",
        f"{db_root}:/db:ro",
        settings.kraken2_image,
        "kraken2",
        "--db",
        f"/db/{job.database_key}",
        "--report",
        "/output/report.txt",
        "--output",
        "/output/output.txt",
        "--use-names",
        "--threads",
        str(settings.kraken2_threads),
        ]
    )
    if read_2 is not None:
        command.append("--paired")
    if read_1.is_gzipped and (read_2 is None or read_2.is_gzipped):
        command.append("--gzip-compressed")
    command.append(f"/input/{read_1.stored_name}")
    if read_2 is not None:
        command.append(f"/input/{read_2.stored_name}")
    return command


def run_mock_job(job: Job, settings: Settings, log_path: Path) -> tuple[Path, Path]:
    output_dir = Path(job.output_dir)
    report_path = output_dir / "report.txt"
    output_path = output_dir / "output.txt"
    rng = random.Random(f"{job.id}:{job.sample_name}:{job.attempt_count}")
    total_reads = 100000
    unclassified = 18000 + rng.randint(0, 2000)
    bacteria = 52000 + rng.randint(0, 3000)
    viruses = 18000 + rng.randint(0, 2000)
    fungi = total_reads - unclassified - bacteria - viruses
    mock_report = [
        f"{100.00:.2f}\t{total_reads}\t0\tR\t1\troot",
        f"{(unclassified / total_reads) * 100:.2f}\t{unclassified}\t{unclassified}\tU\t0\tunclassified",
        f"{(bacteria / total_reads) * 100:.2f}\t{bacteria}\t1200\tD\t2\t  Bacteria",
        f"{((bacteria - 12000) / total_reads) * 100:.2f}\t{bacteria - 12000}\t800\tP\t1224\t    Proteobacteria",
        f"{((bacteria - 24000) / total_reads) * 100:.2f}\t{bacteria - 24000}\t500\tG\t561\t      Escherichia",
        f"{((bacteria - 28000) / total_reads) * 100:.2f}\t{bacteria - 28000}\t250\tS\t562\t        Escherichia coli",
        f"{(viruses / total_reads) * 100:.2f}\t{viruses}\t600\tD\t10239\t  Viruses",
        f"{((viruses - 3000) / total_reads) * 100:.2f}\t{viruses - 3000}\t220\tP\t2559587\t    Pisuviricota",
        f"{(fungi / total_reads) * 100:.2f}\t{fungi}\t350\tD\t4751\t  Fungi",
    ]
    report_path.write_text("\n".join(mock_report) + "\n", encoding="utf-8")
    output_lines = [
        f"mock_read_{index}\tC\t562\t{rng.choice(['A:1', 'B:2', 'C:3'])}"
        for index in range(1, 51)
    ]
    output_path.write_text("\n".join(output_lines) + "\n", encoding="utf-8")
    log_path.write_text(
        "\n".join(
            [
                "S2A-bio mock runner",
                f"job_id={job.id}",
                f"sample_name={job.sample_name}",
                f"runner_mode={job.runner_mode.value}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return report_path, output_path


def run_kraken2_job(
    session: Session,
    job: Job,
    settings: Settings,
    log_path: Path,
) -> tuple[Path, Path]:
    read_files = [job_file for job_file in job.files if job_file.role in {FileRole.READ_1, FileRole.READ_2}]
    command = build_kraken2_command(settings, job, read_files)
    report_path = Path(job.output_dir) / "report.txt"
    output_path = Path(job.output_dir) / "output.txt"
    with log_path.open("w", encoding="utf-8") as log_handle:
        log_handle.write("Executing Kraken2 via Docker\n")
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
                raise JobCanceledError("Running Kraken2 process was canceled.")
            time.sleep(settings.worker_heartbeat_seconds)
        if return_code != 0:
            raise ApiError(
                status_code=500,
                code="runner_failed",
                message=f"Kraken2 exited with code {return_code}.",
                details={"job_id": job.id, "log_path": str(log_path)},
            )
    return report_path, output_path
