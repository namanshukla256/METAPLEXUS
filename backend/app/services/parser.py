from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


RANK_MAP = {
    "R": "root",
    "D": "domain",
    "K": "kingdom",
    "P": "phylum",
    "C": "class",
    "O": "order",
    "F": "family",
    "G": "genus",
    "S": "species",
    "U": "unclassified",
}


@dataclass
class ParsedTaxonRow:
    taxon_name: str
    taxon_id: int | None
    rank_code: str
    normalized_rank: str
    percent_of_reads: float
    reads_direct: int
    reads_clade: int
    depth: int
    parent_taxon_id: int | None
    display_order: int


@dataclass
class ParseOutput:
    rows: list[ParsedTaxonRow]
    summary_metrics: dict[str, Any]
    top_taxa: list[dict[str, Any]]
    phylum_distribution: list[dict[str, Any]]
    kingdom_distribution: list[dict[str, Any]]
    hierarchy_flow: list[dict[str, Any]]
    summary_notes: dict[str, Any]


def normalize_rank(rank_code: str) -> str:
    if rank_code in RANK_MAP:
        return RANK_MAP[rank_code]
    if rank_code.startswith("R"):
        return "root_branch"
    if rank_code.startswith("S"):
        return "subspecies_or_leaf"
    return "other"


def parse_report(report_path: Path) -> ParseOutput:
    rows: list[ParsedTaxonRow] = []
    lineage_stack: dict[int, int | None] = {}
    with report_path.open("r", encoding="utf-8") as handle:
        for index, raw_line in enumerate(handle, start=1):
            line = raw_line.rstrip("\n")
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) < 6:
                continue
            percent = float(parts[0])
            reads_clade = int(parts[1])
            reads_direct = int(parts[2])
            rank_code = parts[3].strip()
            taxon_id = int(parts[4]) if parts[4].strip().isdigit() else None
            label = parts[5]
            depth = 0 if rank_code == "U" else (len(label) - len(label.lstrip(" "))) // 2
            taxon_name = label.strip()
            parent_taxon_id = lineage_stack.get(max(depth - 1, 0)) if depth > 0 else None
            normalized_rank = normalize_rank(rank_code)
            row = ParsedTaxonRow(
                taxon_name=taxon_name,
                taxon_id=taxon_id,
                rank_code=rank_code,
                normalized_rank=normalized_rank,
                percent_of_reads=percent,
                reads_direct=reads_direct,
                reads_clade=reads_clade,
                depth=depth,
                parent_taxon_id=parent_taxon_id,
                display_order=index,
            )
            rows.append(row)
            if rank_code != "U":
                lineage_stack[depth] = taxon_id

    summary_metrics = build_summary_metrics(rows)
    top_taxa = build_top_taxa(rows)
    phylum_distribution = build_rank_distribution(rows, "phylum")
    kingdom_distribution = build_kingdom_distribution(rows)
    hierarchy_flow = build_hierarchy_flow(rows)
    summary_notes = {
        "classification_overview": build_classification_overview(summary_metrics, top_taxa),
        "dominant_group": summary_metrics.get("dominant_group"),
    }
    return ParseOutput(
        rows=rows,
        summary_metrics=summary_metrics,
        top_taxa=top_taxa,
        phylum_distribution=phylum_distribution,
        kingdom_distribution=kingdom_distribution,
        hierarchy_flow=hierarchy_flow,
        summary_notes=summary_notes,
    )


def build_summary_metrics(rows: list[ParsedTaxonRow]) -> dict[str, Any]:
    root_row = next((row for row in rows if row.normalized_rank == "root"), None)
    total_reads = root_row.reads_clade if root_row else max((row.reads_clade for row in rows), default=0)
    unclassified_row = next((row for row in rows if row.rank_code == "U"), None)
    unclassified_reads = unclassified_row.reads_clade if unclassified_row else 0
    classified_reads = max(total_reads - unclassified_reads, 0)
    classified_percent = round((classified_reads / total_reads) * 100, 4) if total_reads else 0.0
    dominant_row = next(
        (
            row
            for row in sorted(rows, key=lambda item: (item.reads_clade, item.percent_of_reads), reverse=True)
            if row.normalized_rank not in {"root", "root_branch", "unclassified", "other"}
        ),
        None,
    )
    return {
        "total_reads": total_reads,
        "classified_reads": classified_reads,
        "unclassified_reads": unclassified_reads,
        "classified_percent": classified_percent,
        "top_taxon_name": dominant_row.taxon_name if dominant_row else None,
        "top_taxon_percent": dominant_row.percent_of_reads if dominant_row else None,
        "dominant_group": dominant_row.normalized_rank if dominant_row else None,
    }


def build_top_taxa(rows: list[ParsedTaxonRow], limit: int = 10) -> list[dict[str, Any]]:
    filtered = [
        row
        for row in rows
        if row.normalized_rank not in {"root", "root_branch", "unclassified", "other"}
    ]
    ordered = sorted(filtered, key=lambda item: (item.reads_clade, item.percent_of_reads), reverse=True)[:limit]
    return [
        {
            "taxon_id": row.taxon_id,
            "taxon_name": row.taxon_name,
            "normalized_rank": row.normalized_rank,
            "percent_of_reads": row.percent_of_reads,
            "reads_clade": row.reads_clade,
        }
        for row in ordered
    ]


def build_rank_distribution(rows: list[ParsedTaxonRow], normalized_rank: str, limit: int = 12) -> list[dict[str, Any]]:
    rank_rows = [row for row in rows if row.normalized_rank == normalized_rank]
    ordered = sorted(rank_rows, key=lambda item: item.reads_clade, reverse=True)[:limit]
    return [
        {
            "taxon_id": row.taxon_id,
            "taxon_name": row.taxon_name,
            "percent_of_reads": row.percent_of_reads,
            "reads_clade": row.reads_clade,
        }
        for row in ordered
    ]


def build_kingdom_distribution(rows: list[ParsedTaxonRow]) -> list[dict[str, Any]]:
    kingdom_rows = build_rank_distribution(rows, "kingdom")
    if kingdom_rows:
        return kingdom_rows
    return build_rank_distribution(rows, "domain")


def build_hierarchy_flow(rows: list[ParsedTaxonRow], limit: int = 250) -> list[dict[str, Any]]:
    visible = [
        row
        for row in rows
        if row.normalized_rank not in {"unclassified", "other"}
    ][:limit]
    return [
        {
            "taxon_id": row.taxon_id,
            "parent_taxon_id": row.parent_taxon_id,
            "taxon_name": row.taxon_name,
            "normalized_rank": row.normalized_rank,
            "reads_clade": row.reads_clade,
            "percent_of_reads": row.percent_of_reads,
            "depth": row.depth,
        }
        for row in visible
    ]


def build_classification_overview(summary_metrics: dict[str, Any], top_taxa: list[dict[str, Any]]) -> str:
    if not summary_metrics["total_reads"]:
        return "No reads were parsed from the Kraken2 report."
    if not top_taxa:
        return "Reads were processed, but no classified taxa were identified."
    top = top_taxa[0]
    return (
        f"Most classified reads map to {top['taxon_name']} "
        f"({top['percent_of_reads']:.2f}% of total reads)."
    )


def write_derived_payloads(output_dir: Path, parse_output: ParseOutput) -> dict[str, Path]:
    payloads = {
        "summary_metrics.json": parse_output.summary_metrics,
        "top_taxa.json": parse_output.top_taxa,
        "phylum_distribution.json": parse_output.phylum_distribution,
        "kingdom_distribution.json": parse_output.kingdom_distribution,
        "hierarchy_flow.json": parse_output.hierarchy_flow,
        "summary_notes.json": parse_output.summary_notes,
        "results_table.json": [asdict(row) for row in parse_output.rows],
    }
    output_paths: dict[str, Path] = {}
    for filename, payload in payloads.items():
        path = output_dir / filename
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        output_paths[filename] = path
    return output_paths

