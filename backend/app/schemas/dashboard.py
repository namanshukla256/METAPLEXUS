from app.schemas.common import ApiModel
from app.schemas.jobs import JobListItemResponse


class DashboardSummaryResponse(ApiModel):
    total_jobs: int
    queued_jobs: int
    running_jobs: int
    completed_jobs: int
    failed_jobs: int
    canceled_jobs: int
    average_classified_percent: float | None = None


class DashboardTaxonResponse(ApiModel):
    taxon_name: str
    average_percent: float
    sample_count: int


class DashboardDistributionResponse(ApiModel):
    taxon_name: str
    average_percent: float


class DashboardResponse(ApiModel):
    runner_mode: str
    workspace_empty: bool
    summary: DashboardSummaryResponse
    recent_jobs: list[JobListItemResponse]
    top_taxa: list[DashboardTaxonResponse]
    recent_distribution: list[DashboardDistributionResponse]
