from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


RANK_COLUMNS = [
    ("kingdom", "kingdom"),
    ("phylum", "phylum"),
    ("tclass", "class"),
    ("order", "order"),
    ("family", "family"),
    ("genus", "genus"),
    ("species", "species"),
    ("subspecies", "subspecies_or_leaf"),
]

RANK_CODE_MAP = {
    "kingdom": "K",
    "phylum": "P",
    "class": "C",
    "order": "O",
    "family": "F",
    "genus": "G",
    "species": "S",
    "subspecies_or_leaf": "S1",
}


@dataclass
class EsVirituVirusRow:
    sample_id: str
    name: str
    description: str
    length: int
    segment: str | None
    accession: str
    assembly: str
    asm_length: int
    kingdom: str
    phylum: str
    tclass: str
    order: str
    family: str
    genus: str
    species: str
    subspecies: str
    rpkmf: float
    read_count: int
    covered_bases: int
    mean_coverage: float
    avg_read_identity: float
    pi: float
    filtered_reads_in_sample: int


@dataclass
class EsVirituParseOutput:
    virus_rows: list[EsVirituVirusRow]
    summary_metrics: dict[str, Any]
    top_viruses: list[dict[str, Any]]
    family_distribution: list[dict[str, Any]]
    taxonomy_rows: list[dict[str, Any]]


def _safe_int(value: str, default: int = 0) -> int:
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def _safe_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def parse_detected_virus_tsv(tsv_path: Path) -> list[EsVirituVirusRow]:
    rows: list[EsVirituVirusRow] = []
    if not tsv_path.exists():
        return rows
    with tsv_path.open("r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for record in reader:
            rows.append(
                EsVirituVirusRow(
                    sample_id=record.get("sample_ID", ""),
                    name=record.get("Name", ""),
                    description=record.get("description", ""),
                    length=_safe_int(record.get("Length", "0")),
                    segment=record.get("Segment") or None,
                    accession=record.get("Accession", ""),
                    assembly=record.get("Assembly", ""),
                    asm_length=_safe_int(record.get("Asm_length", "0")),
                    kingdom=record.get("kingdom", ""),
                    phylum=record.get("phylum", ""),
                    tclass=record.get("tclass", ""),
                    order=record.get("order", ""),
                    family=record.get("family", ""),
                    genus=record.get("genus", ""),
                    species=record.get("species", ""),
                    subspecies=record.get("subspecies", ""),
                    rpkmf=_safe_float(record.get("RPKMF", "0")),
                    read_count=_safe_int(record.get("read_count", "0")),
                    covered_bases=_safe_int(record.get("covered_bases", "0")),
                    mean_coverage=_safe_float(record.get("mean_coverage", "0")),
                    avg_read_identity=_safe_float(record.get("avg_read_identity", "0")),
                    pi=_safe_float(record.get("Pi", "0")),
                    filtered_reads_in_sample=_safe_int(record.get("filtered_reads_in_sample", "0")),
                )
            )
    return rows


def build_esviritu_summary_metrics(
    virus_rows: list[EsVirituVirusRow],
) -> dict[str, Any]:
    virus_count = len(virus_rows)
    filtered_reads = virus_rows[0].filtered_reads_in_sample if virus_rows else 0
    total_viral_reads = sum(v.read_count for v in virus_rows)
    avg_identity = 0.0
    if virus_rows:
        avg_identity = sum(v.avg_read_identity for v in virus_rows) / len(virus_rows)

    top_virus = None
    top_virus_rpkmf = None
    if virus_rows:
        best = max(virus_rows, key=lambda v: v.rpkmf)
        top_virus = best.name
        top_virus_rpkmf = best.rpkmf

    return {
        "virus_count": virus_count,
        "total_filtered_reads": filtered_reads,
        "total_viral_reads": total_viral_reads,
        "viral_percent": round((total_viral_reads / filtered_reads) * 100, 4) if filtered_reads else 0.0,
        "avg_read_identity": round(avg_identity, 4),
        "top_virus_name": top_virus,
        "top_virus_rpkmf": top_virus_rpkmf,
    }


def build_top_viruses(
    virus_rows: list[EsVirituVirusRow],
    limit: int = 10,
) -> list[dict[str, Any]]:
    ordered = sorted(virus_rows, key=lambda v: v.rpkmf, reverse=True)[:limit]
    return [
        {
            "name": v.name,
            "accession": v.accession,
            "family": v.family,
            "species": v.species,
            "rpkmf": v.rpkmf,
            "read_count": v.read_count,
            "covered_bases": v.covered_bases,
            "mean_coverage": v.mean_coverage,
            "avg_read_identity": v.avg_read_identity,
        }
        for v in ordered
    ]


def build_family_distribution(
    virus_rows: list[EsVirituVirusRow],
    limit: int = 12,
) -> list[dict[str, Any]]:
    families: dict[str, dict[str, float | int]] = {}
    for v in virus_rows:
        family = v.family or "Unknown"
        bucket = families.setdefault(family, {"read_count": 0, "rpkmf_total": 0.0, "virus_count": 0})
        bucket["read_count"] += v.read_count
        bucket["rpkmf_total"] += v.rpkmf
        bucket["virus_count"] += 1

    ordered = sorted(families.items(), key=lambda item: item[1]["read_count"], reverse=True)[:limit]
    filtered_reads = virus_rows[0].filtered_reads_in_sample if virus_rows else 0
    return [
        {
            "family": name,
            "read_count": data["read_count"],
            "rpkmf_total": round(data["rpkmf_total"], 4),
            "virus_count": data["virus_count"],
            "percent_of_reads": round((data["read_count"] / filtered_reads) * 100, 4) if filtered_reads else 0.0,
        }
        for name, data in ordered
    ]


def build_taxonomy_rows(virus_rows: list[EsVirituVirusRow]) -> list[dict[str, Any]]:
    """Convert virus rows into JobTaxon-compatible taxonomy rows."""
    taxa: list[dict[str, Any]] = []
    filtered_reads = virus_rows[0].filtered_reads_in_sample if virus_rows else 0

    for index, virus in enumerate(sorted(virus_rows, key=lambda v: v.rpkmf, reverse=True), start=1):
        # Use species-level as the primary taxon row
        taxa.append(
            {
                "taxon_name": virus.name or virus.species,
                "taxon_id": None,
                "rank_code": "S",
                "normalized_rank": "species",
                "percent_of_reads": round((virus.read_count / filtered_reads) * 100, 4) if filtered_reads else 0.0,
                "reads_direct": virus.read_count,
                "reads_clade": virus.read_count,
                "depth": 0,
                "parent_taxon_id": None,
                "display_order": index,
            }
        )
    return taxa


def parse_esviritu_report(
    output_dir: Path,
    sample_name: str,
) -> EsVirituParseOutput:
    detected_tsv = output_dir / f"{sample_name}.detected_virus.info.tsv"
    virus_rows = parse_detected_virus_tsv(detected_tsv)
    summary_metrics = build_esviritu_summary_metrics(virus_rows)
    top_viruses = build_top_viruses(virus_rows)
    family_distribution = build_family_distribution(virus_rows)
    taxonomy_rows = build_taxonomy_rows(virus_rows)

    return EsVirituParseOutput(
        virus_rows=virus_rows,
        summary_metrics=summary_metrics,
        top_viruses=top_viruses,
        family_distribution=family_distribution,
        taxonomy_rows=taxonomy_rows,
    )


def write_esviritu_derived_payloads(
    output_dir: Path,
    parse_output: EsVirituParseOutput,
) -> dict[str, Path]:
    payloads = {
        "esv_summary_metrics.json": parse_output.summary_metrics,
        "esv_top_viruses.json": parse_output.top_viruses,
        "esv_family_distribution.json": parse_output.family_distribution,
        "esv_detected_viruses.json": [asdict(v) for v in parse_output.virus_rows],
    }
    output_paths: dict[str, Path] = {}
    for filename, payload in payloads.items():
        path = output_dir / filename
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        output_paths[filename] = path
    return output_paths
