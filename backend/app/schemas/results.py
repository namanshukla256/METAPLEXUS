from typing import Any

from pydantic import Field

from app.schemas.common import ApiModel
from app.schemas.jobs import ArtifactResponse


class ToolResultSummary(ApiModel):
    tool_source: str
    classification_overview: str = ""
    summary_metrics: dict = Field(default_factory=dict)
    top_taxa: list[dict] = Field(default_factory=list)
    phylum_distribution: list[dict] = Field(default_factory=list)
    kingdom_distribution: list[dict] = Field(default_factory=list)
    hierarchy_flow: list[dict] = Field(default_factory=list)
    # EsViritu-specific
    virus_count: int | None = None
    total_filtered_reads: int | None = None
    top_viruses: list[dict] = Field(default_factory=list)
    family_distribution: list[dict] = Field(default_factory=list)
    detected_viruses: list[dict] = Field(default_factory=list)
    html_report_url: str | None = None


class ResultsSummaryResponse(ApiModel):
    job_id: str
    status: str
    analysis_tools: list[str] = Field(default_factory=lambda: ["kraken2"])
    tool_results: dict[str, ToolResultSummary] = Field(default_factory=dict)
    artifact_links: list[ArtifactResponse] = Field(default_factory=list)
    # Backward-compatible flat fields (from primary/first tool)
    classification_overview: str = ""
    summary_metrics: dict = Field(default_factory=dict)
    top_taxa: list[dict] = Field(default_factory=list)
    phylum_distribution: list[dict] = Field(default_factory=list)
    kingdom_distribution: list[dict] = Field(default_factory=list)
    hierarchy_flow: list[dict] = Field(default_factory=list)


class ResultsTableResponse(ApiModel):
    job_id: str
    tool_source: str = "kraken2"
    page: int
    page_size: int
    total: int
    items: list[dict]
