from app.schemas.common import ApiModel
from app.schemas.runtime import JobRuntimeConfigInput


class BatchSampleEntry(ApiModel):
    sample_name: str
    sample_type: str
    host_label: str
    database_key: str = ""
    analysis_tools: list[str] = ["kraken2"]
    runtime_config: JobRuntimeConfigInput | None = None
    notes: str | None = None
    read_1_filename: str
    read_2_filename: str | None = None


class BatchJobCreated(ApiModel):
    id: str
    sample_name: str
    status: str


class BatchJobError(ApiModel):
    sample_name: str
    error: str


class BatchCreateResponse(ApiModel):
    created: list[BatchJobCreated]
    errors: list[BatchJobError]
    total_submitted: int
    total_created: int
    total_errors: int
