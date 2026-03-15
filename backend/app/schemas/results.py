from app.schemas.common import ApiModel
from app.schemas.jobs import ArtifactResponse


class ResultsSummaryResponse(ApiModel):
    job_id: str
    status: str
    classification_overview: str
    summary_metrics: dict
    top_taxa: list[dict]
    phylum_distribution: list[dict]
    kingdom_distribution: list[dict]
    hierarchy_flow: list[dict]
    artifact_links: list[ArtifactResponse]


class ResultsTableResponse(ApiModel):
    job_id: str
    page: int
    page_size: int
    total: int
    items: list[dict]
