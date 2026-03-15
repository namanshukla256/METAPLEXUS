from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langgraph.prebuilt import create_react_agent

from app.agent.prompts import SYSTEM_PROMPT
from app.core.config import Settings


def create_agent(llm: BaseChatModel, tools: list, settings: Settings):
    return create_react_agent(
        llm,
        tools,
        prompt=SYSTEM_PROMPT,
    )
