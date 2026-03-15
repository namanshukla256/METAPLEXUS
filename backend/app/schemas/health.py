from app.schemas.common import ApiModel


class HealthResponse(ApiModel):
    status: str
    database_ok: bool
    runner_mode: str
    data_dir: str
    database_url: str
    kraken2_db_root: str

