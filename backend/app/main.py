"""FastAPI application factory mounting MCP v2 Streamable HTTP and LangGraph agent."""

from __future__ import annotations

import sqlite3
import threading
import weakref
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.sqlite import SqliteSaver
from mcp.server.transport_security import TransportSecuritySettings

from app.agent.graph import build_agent_graph
from app.api.routes_audit import router as audit_router
from app.api.routes_chat import router as chat_router
from app.api.routes_hitl import router as hitl_router
from app.api.routes_presets import router as presets_router
from app.config import resolve_db_path, settings
from app.db import init_db
from mcp_server.server import create_mcp_server


class _LockBox:
    """Weakref-capable context manager wrapper around threading.Lock."""

    def __init__(self) -> None:
        self.lock = threading.Lock()

    def __enter__(self) -> "_LockBox":
        self.lock.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.lock.release()


class ThreadLockRegistry:
    """App-scoped per-thread_id lock registry without unbounded memory retention."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._locks: weakref.WeakValueDictionary[str, _LockBox] = weakref.WeakValueDictionary()

    def get(self, thread_id: str) -> _LockBox:
        with self._guard:
            box = self._locks.get(thread_id)
            if box is None:
                box = _LockBox()
                self._locks[thread_id] = box
            return box


def create_app(db_path: str | Path | None = None) -> FastAPI:
    """Create an isolated FastAPI + MCPServer + SqliteSaver application instance."""
    resolved_db = resolve_db_path(db_path)
    mcp = create_mcp_server(db_path=resolved_db)
    mcp_http_app = mcp.streamable_http_app(
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=False,
        )
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        init_db(resolved_db)
        checkpoint_conn = sqlite3.connect(str(resolved_db), check_same_thread=False)
        checkpoint_conn.execute("PRAGMA journal_mode=WAL;")
        checkpoint_conn.execute("PRAGMA busy_timeout=5000;")
        checkpointer = SqliteSaver(checkpoint_conn)
        checkpointer.setup()

        application.state.db_path = resolved_db
        application.state.mcp = mcp
        application.state.thread_locks = ThreadLockRegistry()
        application.state.agent_graph = build_agent_graph(
            checkpointer=checkpointer,
            db_path=resolved_db,
        )

        try:
            async with mcp.session_manager.run():
                yield
        finally:
            checkpoint_conn.close()

    application = FastAPI(title="SentinelMCP", version="0.1.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(chat_router)
    application.include_router(hitl_router)
    application.include_router(audit_router)
    application.include_router(presets_router)

    # Mounted AFTER all /api routes so FastAPI endpoints take precedence
    application.mount("/", mcp_http_app)
    return application


app = create_app()
