from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from _job_workflow import (
    FIXTURE_DATABASE_KEY,
    delete_jobs_with_note_prefix,
    ensure_fixture_fastq_pair,
    ensure_placeholder_database,
    get_runtime_settings,
    job_summary,
    mark_job_failed,
    mark_job_running,
    process_job,
    setup_workspace,
    submit_job_from_paths,
)
from app.core.enums import RunnerMode


def seed_fixture_jobs(replace_existing: bool) -> list[dict[str, object]]:
    settings = get_runtime_settings(RunnerMode.MOCK)
    setup_workspace(settings)
    ensure_placeholder_database(settings, FIXTURE_DATABASE_KEY)
    read_1_path, read_2_path = ensure_fixture_fastq_pair(settings)
    if replace_existing:
        delete_jobs_with_note_prefix("[seed:")

    complete_alpha = submit_job_from_paths(
        settings=settings,
        sample_name="Fixture Alpha",
        sample_type="Mock paired-end",
        host_label="Human plasma",
        notes="[seed:fixture] complete dashboard example",
        database_key=FIXTURE_DATABASE_KEY,
        read_1_path=read_1_path,
        read_2_path=read_2_path,
    )
    complete_beta = submit_job_from_paths(
        settings=settings,
        sample_name="Fixture Beta",
        sample_type="Mock paired-end",
        host_label="Wastewater",
        notes="[seed:fixture] complete results example",
        database_key=FIXTURE_DATABASE_KEY,
        read_1_path=read_1_path,
        read_2_path=read_2_path,
    )
    running_job = submit_job_from_paths(
        settings=settings,
        sample_name="Fixture Gamma",
        sample_type="Mock paired-end",
        host_label="Bronchoalveolar lavage",
        notes="[seed:fixture] active polling example",
        database_key=FIXTURE_DATABASE_KEY,
        read_1_path=read_1_path,
        read_2_path=read_2_path,
    )
    failed_job = submit_job_from_paths(
        settings=settings,
        sample_name="Fixture Delta",
        sample_type="Mock paired-end",
        host_label="Soil metagenome",
        notes="[seed:fixture] failed state example",
        database_key=FIXTURE_DATABASE_KEY,
        read_1_path=read_1_path,
        read_2_path=read_2_path,
    )

    summaries = [
        job_summary(process_job(complete_alpha, settings)),
        job_summary(process_job(complete_beta, settings)),
        job_summary(mark_job_running(running_job, "Fixture worker heartbeat: Kraken2 still processing.")),
        job_summary(mark_job_failed(failed_job, "Fixture runner error: unable to mount placeholder Docker volume.")),
    ]
    return summaries


def seed_real_completed_job(
    *,
    replace_existing: bool,
    read_1_path: Path,
    read_2_path: Path,
    database_key: str,
) -> list[dict[str, object]]:
    settings = get_runtime_settings(RunnerMode.KRAKEN2)
    setup_workspace(settings)
    if replace_existing:
        delete_jobs_with_note_prefix("[seed:real]")
    job_id = submit_job_from_paths(
        settings=settings,
        sample_name="Real Fixture Run",
        sample_type="Kraken2 paired-end",
        host_label="Local acceptance dataset",
        notes="[seed:real] generated from bundled FASTQ assets",
        database_key=database_key,
        read_1_path=read_1_path,
        read_2_path=read_2_path,
    )
    return [job_summary(process_job(job_id, settings))]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Seed MetaPlexus jobs into the local SQLite database.")
    parser.add_argument(
        "--mode",
        choices=("fixture", "real"),
        default="fixture",
        help="Create lightweight mock fixtures or a real completed Kraken2 run.",
    )
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="Remove older seed jobs that use the same note prefix before seeding.",
    )
    parser.add_argument(
        "--read-1",
        default="data/Control_S4_R1_001.fastq",
        help="Real-mode only: path to the first FASTQ file.",
    )
    parser.add_argument(
        "--read-2",
        default="data/Control_S4_R2_001.fastq",
        help="Real-mode only: path to the second FASTQ file.",
    )
    parser.add_argument(
        "--database-key",
        default="k2_viral_20260226",
        help="Real-mode only: Kraken2 database folder under DATA_DIR.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.mode == "fixture":
        summaries = seed_fixture_jobs(args.replace_existing)
    else:
        summaries = seed_real_completed_job(
            replace_existing=args.replace_existing,
            read_1_path=Path(args.read_1).resolve(),
            read_2_path=Path(args.read_2).resolve(),
            database_key=args.database_key,
        )
    print(json.dumps({"mode": args.mode, "jobs": summaries}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
