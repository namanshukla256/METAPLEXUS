from app.schemas.common import ApiModel


class DatabaseOptionResponse(ApiModel):
    key: str
    label: str
    path: str


class DatabaseListResponse(ApiModel):
    items: list[DatabaseOptionResponse]
    esviritu_available: bool = False
