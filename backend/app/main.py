from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect
from starlette.formparsers import MultiPartParser

from backend.app.api.errors import register_error_handlers
from backend.app.api.routes import MAX_IMAGE_BYTES, router
from backend.app.db import models  # noqa: F401 - register ORM models with metadata
from backend.app.db.database import SessionLocal, engine
from backend.app.db.seed import seed_dev_user
from backend.app.gateway.pipeline import GATEWAY_STUBS

# Every accepted body is below this cap, so Starlette's spooled upload stays in memory.
MAX_MULTIPART_BODY_BYTES = MAX_IMAGE_BYTES + 512 * 1024
MultiPartParser.spool_max_size = MAX_MULTIPART_BODY_BYTES


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("APP_ENV", "dev").lower() != "dev" and any(GATEWAY_STUBS.values()):
        raise RuntimeError("Gateway stubs are present; APP_ENV=dev is required.")
    if not inspect(engine).has_table("users"):
        raise RuntimeError("Database schema is missing; run python tasks.py migrate first.")
    with SessionLocal() as db:
        seed_dev_user(db)
    yield


class InMemoryBodyLimitMiddleware:
    """Bounds multipart body memory before Starlette parses uploaded files."""

    def __init__(self, app, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def _send_too_large(self, send) -> None:
        payload = (
            b'{"error":{"code":"REQUEST_TOO_LARGE",'
            b'"message":"Request exceeds the in-memory upload limit."}}'
        )
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send({"type": "http.response.body", "body": payload})

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or scope.get("path") != "/api/v1/analyze":
            await self.app(scope, receive, send)
            return
        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        content_length = headers.get(b"content-length")
        if content_length is not None:
            try:
                if int(content_length) > self.max_bytes:
                    await self._send_too_large(send)
                    return
            except ValueError:
                pass

        received_bytes = 0
        messages = []
        while True:
            message = await receive()
            if message["type"] != "http.request":
                messages.append(message)
                if message["type"] == "http.disconnect":
                    break
                continue
            chunk = message.get("body", b"")
            if received_bytes + len(chunk) > self.max_bytes:
                await self._send_too_large(send)
                return
            received_bytes += len(chunk)
            messages.append(message)
            if not message.get("more_body", False):
                break

        index = 0

        async def replay_receive():
            nonlocal index
            if index < len(messages):
                current = messages[index]
                index += 1
                return current
            return {"type": "http.request", "body": b"", "more_body": False}

        await self.app(scope, replay_receive, send)


app = FastAPI(
    title="InvestiGaze Foundation API",
    version="0.1.0",
    description="Local advisory screening prototype; all analysis components are foundation stubs.",
    lifespan=lifespan,
)
app.add_middleware(InMemoryBodyLimitMiddleware, max_bytes=MAX_MULTIPART_BODY_BYTES)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
register_error_handlers(app)
app.include_router(router)
