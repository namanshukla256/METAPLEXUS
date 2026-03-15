from app.schemas.common import ApiModel


class CompareJobSummary(ApiModel):
    job_id: str
    sample_name: str
    database_key: str | None = None
    total_reads: int
    classified_reads: int
    classified_percent: float
    top_taxon_name: str | None = None
    top_taxon_percent: float | None = None
    shannon_index: float | None = None
    simpson_index: float | None = None
    total_taxa_count: int = 0


class CompareTaxonEntry(ApiModel):
    taxon_name: str
    normalized_rank: str
    taxon_id: int | None = None
    per_job: dict[str, float]


class StackedCompositionEntry(ApiModel):
    taxon_name: str
    taxon_id: int | None = None
    percent: float


class CompareOverlap(ApiModel):
    shared_species: list[str]
    unique_per_job: dict[str, list[str]]
    shared_count: int
    unique_counts: dict[str, int]


class CompareResponse(ApiModel):
    rank: str = "species"
    job_summaries: list[CompareJobSummary]
    merged_taxa: list[CompareTaxonEntry]
    stacked_compositions: dict[str, list[StackedCompositionEntry]]
    overlap: CompareOverlap
