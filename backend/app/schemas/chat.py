from datetime import datetime

from app.schemas.common import ApiModel


class ChatRequest(ApiModel):
    message: str
    session_id: str | None = None
    job_id: str | None = None


class ChatMessageSchema(ApiModel):
    role: str
    content: str
    timestamp: datetime | None = None


class ChatResponse(ApiModel):
    session_id: str
    message: ChatMessageSchema
    sources: list[str] | None = None
