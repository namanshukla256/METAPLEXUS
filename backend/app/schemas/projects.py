from datetime import datetime

from pydantic import Field

from app.schemas.common import ApiModel


class ProjectCreate(ApiModel):
    name: str = Field(min_length=1, max_length=255)
    handle: str = Field(min_length=1, max_length=128, pattern=r"^[a-z0-9][a-z0-9\-]*$")
    description: str | None = None


class ProjectUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None


class ProjectResponse(ApiModel):
    id: int
    name: str
    handle: str
    description: str | None = None
    job_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProjectListResponse(ApiModel):
    items: list[ProjectResponse]
    count: int
