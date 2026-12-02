import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import configure_logging

logger = logging.getLogger("app.request")

DESCRIPTION = """
A lightweight project management platform API.

**Authentication**: obtain a JWT access token from /auth/login (or /auth/register),
then click *Authorize* and paste it. Logging out revokes the token.

**Authorization**: every project/task endpoint is protected by a centralized
Policy-Based Access Control engine (no RBAC). Policies live in a single module
and are evaluated in one place.
"""


def create_app() -> FastAPI:
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_tags=[
            {"name": "Authentication", "description": "Registration, login and token revocation"},
            {"name": "Projects", "description": "Project CRUD and membership"},
            {"name": "Tasks", "description": "Task CRUD, search, filters and pagination"},
            {"name": "Dashboard", "description": "Aggregated statistics"},
            {"name": "Health", "description": "Service health check"},
        ],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "Unhandled exception request_id=%s method=%s path=%s",
                request_id,
                request.method,
                request.url.path,
            )
            raise
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "%s %s -> %d %.1fms request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            request_id,
        )
        response.headers["X-Request-ID"] = request_id
        return response

    @app.get("/health", tags=["Health"], summary="Service health check")
    def health() -> dict:
        return {"status": "ok", "version": settings.app_version}

    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
