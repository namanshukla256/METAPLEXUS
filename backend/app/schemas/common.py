from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)


class TimestampedModel(ApiModel):
    created_at: datetime | None = None
    updated_at: datetime | None = None

