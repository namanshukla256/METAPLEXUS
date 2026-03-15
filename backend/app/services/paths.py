from dataclasses import dataclass
from pathlib import Path

from app.core.config import Settings


@dataclass(frozen=True)
class JobPaths:
    job_id: str
    base_dir: Path
    input_dir: Path
    output_dir: Path
    log_dir: Path


def ensure_global_paths(settings: Settings) -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "jobs").mkdir(parents=True, exist_ok=True)
    settings.resolve_database_path().parent.mkdir(parents=True, exist_ok=True)


def ensure_job_directories(job_id: str, settings: Settings) -> JobPaths:
    ensure_global_paths(settings)
    base_dir = settings.data_dir / "jobs" / job_id
    input_dir = base_dir / "input"
    output_dir = base_dir / "output"
    log_dir = base_dir / "logs"
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    return JobPaths(
        job_id=job_id,
        base_dir=base_dir,
        input_dir=input_dir,
        output_dir=output_dir,
        log_dir=log_dir,
    )

