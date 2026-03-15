from __future__ import annotations

import asyncio
import json
import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from langchain_core.messages import HumanMessage
from sse_starlette.sse import EventSourceResponse

from app.core.config import Settings, get_settings
from app.schemas.chat import ChatMessageSchema, ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

chat_router = APIRouter(prefix="/api/v1")


def _get_agent(request: Request):
    return request.app.state.agent_executor


def _get_session_store(request: Request):
    return request.app.state.session_store


def _extract_answer(result: dict) -> str:
    """Extract the final assistant text from a langgraph agent result."""
    messages = result.get("messages", [])
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "ai" and msg.content:
            return msg.content
    return "I couldn't generate a response."


@chat_router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    request: Request,
    settings: Settings = Depends(lambda: get_settings()),
):
    agent = _get_agent(request)
    session_store = _get_session_store(request)

    if agent is None:
        return JSONResponse(
            status_code=503,
            content={"detail": "AI agent is not configured. Check LLM_PROVIDER and API keys."},
        )

    session_id = body.session_id or str(uuid.uuid4())
    session = session_store.get_or_create(session_id, job_context=body.job_id)

    user_text = body.message
    if body.job_id and not session.messages:
        user_text = f"[Context: The user is viewing job {body.job_id}]\n\n{body.message}"

    session.add_human(body.message)

    # Build messages list for langgraph agent: history + current message
    input_messages = list(session.messages[:-1]) + [HumanMessage(content=user_text)]

    try:
        result = await asyncio.to_thread(
            agent.invoke,
            {"messages": input_messages},
        )
        answer = _extract_answer(result)
    except Exception:
        logger.exception("Agent invocation failed")
        answer = "Sorry, I encountered an error processing your request. Please check that the LLM service is running."

    session.add_ai(answer)

    return ChatResponse(
        session_id=session_id,
        message=ChatMessageSchema(
            role="assistant",
            content=answer,
            timestamp=datetime.utcnow(),
        ),
    )


@chat_router.post("/chat/stream")
async def chat_stream(
    body: ChatRequest,
    request: Request,
    settings: Settings = Depends(lambda: get_settings()),
):
    agent = _get_agent(request)
    session_store = _get_session_store(request)

    if agent is None:
        return JSONResponse(
            status_code=503,
            content={"detail": "AI agent is not configured. Check LLM_PROVIDER and API keys."},
        )

    session_id = body.session_id or str(uuid.uuid4())
    session = session_store.get_or_create(session_id, job_context=body.job_id)

    user_text = body.message
    if body.job_id and not session.messages:
        user_text = f"[Context: The user is viewing job {body.job_id}]\n\n{body.message}"

    session.add_human(body.message)

    input_messages = list(session.messages[:-1]) + [HumanMessage(content=user_text)]

    async def event_generator():
        full_response = ""
        try:
            result = await asyncio.to_thread(
                agent.invoke,
                {"messages": input_messages},
            )
            answer = _extract_answer(result)
            chunk_size = 8
            for i in range(0, len(answer), chunk_size):
                chunk = answer[i : i + chunk_size]
                full_response += chunk
                yield {"event": "token", "data": json.dumps({"token": chunk})}
                await asyncio.sleep(0.02)
        except Exception:
            logger.exception("Agent streaming failed")
            error_msg = "Sorry, I encountered an error. Please check that the LLM service is running."
            yield {"event": "token", "data": json.dumps({"token": error_msg})}
            full_response = error_msg

        session.add_ai(full_response)
        yield {
            "event": "done",
            "data": json.dumps({"session_id": session_id, "done": True}),
        }

    return EventSourceResponse(event_generator())


@chat_router.delete("/chat/sessions/{session_id}")
async def delete_session(session_id: str, request: Request):
    session_store = _get_session_store(request)
    deleted = session_store.delete(session_id)
    return {"deleted": deleted, "session_id": session_id}
