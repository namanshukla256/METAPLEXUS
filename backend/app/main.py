import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth_routes import auth_router
from app.api.chat_routes import chat_router
from app.api.project_routes import project_router
from app.api.routes import router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.errors import register_error_handlers
from app.services.paths import ensure_global_paths

logger = logging.getLogger(__name__)


def _init_agent(app: FastAPI) -> None:
    """Try to initialise the LangChain agent. Non-fatal on failure."""
    settings = get_settings()
    try:
        from app.agent.agent import create_agent
        from app.agent.llm import create_llm
        from app.agent.session import SessionStore
        from app.agent.tools import create_tools

        llm = create_llm(settings)
        tools = create_tools(SessionLocal)
        app.state.agent_executor = create_agent(llm, tools, settings)
        app.state.session_store = SessionStore(ttl_minutes=60)
        logger.info("AI agent initialised (provider=%s)", settings.llm_provider)
    except Exception:
        logger.warning("AI agent could not be initialised — chat endpoints will return 503", exc_info=True)
        app.state.agent_executor = None
        app.state.session_store = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    ensure_global_paths(settings)
    init_db()
    _init_agent(app)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="S2A-bio API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(project_router)
    app.include_router(router)
    app.include_router(chat_router)
    return app


app = create_app()


def run() -> None:
    settings = get_settings()
    uvicorn.run("app.main:app", host=settings.api_host, port=settings.api_port, reload=False)
