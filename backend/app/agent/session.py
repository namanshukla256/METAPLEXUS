from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage


@dataclass
class ChatSession:
    session_id: str
    messages: list[BaseMessage] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_active: datetime = field(default_factory=datetime.utcnow)
    job_context: str | None = None

    def add_human(self, text: str) -> None:
        self.messages.append(HumanMessage(content=text))
        self.last_active = datetime.utcnow()

    def add_ai(self, text: str) -> None:
        self.messages.append(AIMessage(content=text))
        self.last_active = datetime.utcnow()


class SessionStore:
    def __init__(self, ttl_minutes: int = 60) -> None:
        self._sessions: dict[str, ChatSession] = {}
        self._ttl = timedelta(minutes=ttl_minutes)

    def get_or_create(self, session_id: str, job_context: str | None = None) -> ChatSession:
        self._evict_stale()
        if session_id not in self._sessions:
            self._sessions[session_id] = ChatSession(
                session_id=session_id,
                job_context=job_context,
            )
        session = self._sessions[session_id]
        session.last_active = datetime.utcnow()
        return session

    def delete(self, session_id: str) -> bool:
        return self._sessions.pop(session_id, None) is not None

    def _evict_stale(self) -> None:
        cutoff = datetime.utcnow() - self._ttl
        self._sessions = {
            k: v for k, v in self._sessions.items()
            if v.last_active > cutoff
        }
