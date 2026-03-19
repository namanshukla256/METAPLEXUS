from __future__ import annotations

from typing import Any

from langchain_core.tools import tool
from sqlalchemy.orm import Session, sessionmaker

from app.core.enums import JobStatus
from app.db.models import Job, JobResult, JobTaxon


def _fmt_number(n: int) -> str:
    return f"{n:,}"


def _fmt_percent(p: float) -> str:
    return f"{p:.2f}%"


def create_tools(session_factory: sessionmaker) -> list:
    """Build the LangChain tools, each closing over a DB session factory."""

    @tool
    def get_job_summary(job_id: str) -> str:
        """Get classification summary for a specific analysis job.
        Returns sample info, read counts, classification rate, top taxon,
        and distribution data. Use this when asked about a specific sample's results."""
        session: Session = session_factory()
        try:
            job = session.query(Job).filter(Job.id == job_id).first()
            if not job:
                # Try matching by sample name (partial)
                job = session.query(Job).filter(Job.sample_name.ilike(f"%{job_id}%")).first()
            if not job:
                return f"No job found matching '{job_id}'."
            if job.status != JobStatus.COMPLETE:
                return f"Job '{job.sample_name}' has status '{job.status.value}' — no results yet."
            r: JobResult | None = job.result
            if not r:
                return f"Job '{job.sample_name}' is complete but has no result data."

            lines = [
                f"Sample: {job.sample_name}",
                f"Type: {job.sample_type} | Host: {job.host_label}",
                f"Database: {job.database_key}",
                f"Job ID: {job.id}",
                "",
                f"Total reads: {_fmt_number(r.total_reads)}",
                f"Classified: {_fmt_number(r.classified_reads)} ({_fmt_percent(r.classified_percent)})",
                f"Unclassified: {_fmt_number(r.unclassified_reads)}",
                f"Top taxon: {r.top_taxon_name} ({_fmt_percent(r.top_taxon_percent or 0)})",
                f"Dominant group: {r.dominant_group or 'N/A'}",
            ]

            # Top taxa
            top_taxa: list[dict[str, Any]] = r.top_taxa_json.get("items", []) if r.top_taxa_json else []
            if top_taxa:
                lines.append("")
                lines.append("Top taxa:")
                for t in top_taxa[:10]:
                    name = t.get("taxon_name", "?")
                    rank = t.get("normalized_rank", "?")
                    pct = t.get("percent_of_reads", 0)
                    lines.append(f"  - {name} ({rank}): {_fmt_percent(pct)}")

            # Kingdom distribution
            kingdoms: list[dict[str, Any]] = r.kingdom_distribution_json.get("items", []) if r.kingdom_distribution_json else []
            if kingdoms:
                lines.append("")
                lines.append("Kingdom distribution:")
                for k in kingdoms:
                    lines.append(f"  - {k.get('label', '?')}: {_fmt_percent(k.get('percent', 0))}")

            # Phylum distribution
            phyla: list[dict[str, Any]] = r.phylum_distribution_json.get("items", []) if r.phylum_distribution_json else []
            if phyla:
                lines.append("")
                lines.append("Phylum distribution:")
                for p in phyla[:10]:
                    lines.append(f"  - {p.get('label', '?')}: {_fmt_percent(p.get('percent', 0))}")

            return "\n".join(lines)
        finally:
            session.close()

    @tool
    def query_taxa(
        job_id: str,
        rank: str = "",
        min_percent: float = 0.0,
        limit: int = 20,
    ) -> str:
        """Query taxonomy data for a specific job with optional filters.
        Use rank filter: species, genus, family, order, class, phylum, kingdom, domain.
        Use min_percent to filter out low-abundance taxa."""
        session: Session = session_factory()
        try:
            job = session.query(Job).filter(Job.id == job_id).first()
            if not job:
                job = session.query(Job).filter(Job.sample_name.ilike(f"%{job_id}%")).first()
            if not job:
                return f"No job found matching '{job_id}'."

            q = session.query(JobTaxon).filter(JobTaxon.job_id == job.id)
            if rank:
                q = q.filter(JobTaxon.normalized_rank == rank.lower())
            if min_percent > 0:
                q = q.filter(JobTaxon.percent_of_reads >= min_percent)
            q = q.order_by(JobTaxon.reads_clade.desc()).limit(limit)
            taxa = q.all()

            if not taxa:
                msg = f"No taxa found for job '{job.sample_name}'"
                if rank:
                    msg += f" at rank '{rank}'"
                if min_percent > 0:
                    msg += f" above {_fmt_percent(min_percent)}"
                return msg + "."

            lines = [f"Taxa for '{job.sample_name}' (showing {len(taxa)} results):"]
            lines.append(f"{'Name':<35} {'Rank':<12} {'% Reads':>10} {'Clade Reads':>14} {'Direct Reads':>14}")
            lines.append("-" * 90)
            for t in taxa:
                lines.append(
                    f"{t.taxon_name:<35} {t.normalized_rank:<12} "
                    f"{_fmt_percent(t.percent_of_reads):>10} "
                    f"{_fmt_number(t.reads_clade):>14} "
                    f"{_fmt_number(t.reads_direct):>14}"
                )
            return "\n".join(lines)
        finally:
            session.close()

    @tool
    def list_available_jobs(status: str = "") -> str:
        """List all analysis jobs. Optionally filter by status (complete, running, failed, etc).
        Use this to discover available job IDs and sample names."""
        session: Session = session_factory()
        try:
            q = session.query(Job).order_by(Job.created_at.desc())
            if status:
                q = q.filter(Job.status == status.lower())
            jobs = q.limit(50).all()

            if not jobs:
                return "No jobs found" + (f" with status '{status}'." if status else ".")

            lines = [f"Available jobs ({len(jobs)} total):"]
            lines.append(f"{'ID':<38} {'Sample':<30} {'Status':<10} {'Type':<10} {'Database':<20}")
            lines.append("-" * 112)
            for j in jobs:
                lines.append(
                    f"{j.id:<38} {j.sample_name:<30} {j.status.value:<10} "
                    f"{j.sample_type:<10} {j.database_key:<20}"
                )
            return "\n".join(lines)
        finally:
            session.close()

    @tool
    def compare_jobs(job_ids: list[str]) -> str:
        """Compare classification metrics across multiple jobs.
        Provide a list of job IDs to see side-by-side comparison of read counts,
        classification rates, and top taxa."""
        session: Session = session_factory()
        try:
            if len(job_ids) < 2:
                return "Please provide at least 2 job IDs to compare."

            rows: list[tuple[Job, JobResult | None]] = []
            for jid in job_ids:
                job = session.query(Job).filter(Job.id == jid).first()
                if not job:
                    job = session.query(Job).filter(Job.sample_name.ilike(f"%{jid}%")).first()
                if not job:
                    return f"Job not found: '{jid}'"
                primary_result = job.results[0] if job.results else None
                rows.append((job, primary_result))

            lines = ["Comparison of jobs:"]
            lines.append("")
            header = f"{'Metric':<25}"
            for job, _ in rows:
                header += f" {job.sample_name[:20]:<22}"
            lines.append(header)
            lines.append("-" * (25 + 22 * len(rows)))

            def add_row(label: str, values: list[str]) -> None:
                row = f"{label:<25}"
                for v in values:
                    row += f" {v:<22}"
                lines.append(row)

            add_row("Status", [j.status.value for j, _ in rows])
            add_row("Sample type", [j.sample_type for j, _ in rows])
            add_row("Database", [j.database_key for j, _ in rows])
            add_row("Total reads", [_fmt_number(r.total_reads) if r else "N/A" for _, r in rows])
            add_row("Classified reads", [_fmt_number(r.classified_reads) if r else "N/A" for _, r in rows])
            add_row("Classified %", [_fmt_percent(r.classified_percent) if r else "N/A" for _, r in rows])
            add_row("Top taxon", [r.top_taxon_name or "N/A" if r else "N/A" for _, r in rows])
            add_row("Top taxon %", [_fmt_percent(r.top_taxon_percent or 0) if r else "N/A" for _, r in rows])
            add_row("Dominant group", [r.dominant_group or "N/A" if r else "N/A" for _, r in rows])

            return "\n".join(lines)
        finally:
            session.close()

    return [get_job_summary, query_taxa, list_available_jobs, compare_jobs]
