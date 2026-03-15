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
    QA_NOTE_PREFIX,
    delete_jobs_with_note_prefix,
    ensure_fixture_fastq_pair,
    ensure_placeholder_database,
    get_runtime_settings,
    job_summary,
    process_job,
    setup_workspace,
    submit_job_from_paths,
)
from app.core.enums import RunnerMode


def validate_completed_job(job) -> dict[str, object]:
    if job.status.value != "complete":
        raise RuntimeError(
            "Expected a completed job, "
            f"received '{job.status.value}' with error '{job.error_message or 'none'}'. "
            f"Check logs under {job.log_dir}."
        )
    if job.result is None:
        raise RuntimeError("Expected job results to be published, but `job.result` is missing.")
    if len(job.taxa) == 0:
        raise RuntimeError("Expected parsed taxonomy rows, but no `job_taxa` rows were stored.")
    artifact_labels = {artifact.label for artifact in job.artifacts}
    required_labels = {"Kraken2 report", "Kraken2 output", "Runner log"}
    missing = sorted(required_labels - artifact_labels)
    if missing:
        raise RuntimeError(f"Missing required artifacts: {', '.join(missing)}.")
    return {
        "job": job_summary(job),
        "top_taxon": job.result.top_taxon_name,
        "classification_overview": job.result.summary_notes_json.get("classification_overview"),
        "artifacts": sorted(artifact_labels),
    }


def run_mock_qa(replace_existing: bool) -> dict[str, object]:
    settings = get_runtime_settings(RunnerMode.MOCK)
    setup_workspace(settings)
    ensure_placeholder_database(settings, FIXTURE_DATABASE_KEY)
    read_1_path, read_2_path = ensure_fixture_fastq_pair(settings)
    if replace_existing:
        delete_jobs_with_note_prefix(QA_NOTE_PREFIX)
    job_id = submit_job_from_paths(
        settings=settings,
        sample_name="Mock QA Run",
        sample_type="Mock paired-end",
        host_label="QA workspace",
        notes=f"{QA_NOTE_PREFIX} mock workflow validation",
        database_key=FIXTURE_DATABASE_KEY,
        read_1_path=read_1_path,
        read_2_path=read_2_path,
    )
    return validate_completed_job(process_job(job_id, settings))


def run_real_qa(
    *,
    replace_existing: bool,
    read_1_path: Path,
    read_2_path: Path,
    database_key: str,
) -> dict[str, object]:
    settings = get_runtime_settings(RunnerMode.KRAKEN2)
    setup_workspace(settings)
    if replace_existing:
        delete_jobs_with_note_prefix(QA_NOTE_PREFIX)
    job_id = submit_job_from_paths(
        settings=settings,
        sample_name="Real QA Run",
        sample_type="Kraken2 paired-end",
        host_label="Bundled acceptance dataset",
        notes=f"{QA_NOTE_PREFIX} kraken2 acceptance run",
        database_key=database_key,
        read_1_path=read_1_path,
        read_2_path=read_2_path,
    )
    return validate_completed_job(process_job(job_id, settings))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a local MetaPlexus QA workflow and print the published result summary.")
    parser.add_argument(
        "--mode",
        choices=("mock", "kraken2"),
        default="mock",
        help="Use the fast mock runner or the real Dockerized Kraken2 workflow.",
    )
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="Remove older QA jobs that use the shared QA note prefix before running.",
    )
    parser.add_argument(
        "--read-1",
        default="data/Control_S4_R1_001.fastq",
        help="Kraken2 mode only: path to the first FASTQ file.",
    )
    parser.add_argument(
        "--read-2",
        default="data/Control_S4_R2_001.fastq",
        help="Kraken2 mode only: path to the second FASTQ file.",
    )
    parser.add_argument(
        "--database-key",
        default="k2_viral_20260226",
        help="Kraken2 mode only: Kraken2 database folder under DATA_DIR.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.mode == "mock":
        result = run_mock_qa(args.replace_existing)
    else:
        result = run_real_qa(
            replace_existing=args.replace_existing,
            read_1_path=Path(args.read_1).resolve(),
            read_2_path=Path(args.read_2).resolve(),
            database_key=args.database_key,
        )
    print(json.dumps({"mode": args.mode, "result": result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
