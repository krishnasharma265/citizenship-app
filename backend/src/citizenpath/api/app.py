import json
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware

from citizenpath.api.errors import failure, http_error, invalid_input
from citizenpath.settings import Settings


def build_app(
    settings: Settings,
    logger: logging.Logger,
    resources: Callable[[FastAPI], AbstractAsyncContextManager[None]],
) -> FastAPI:
    def emit(event: str, level: int = logging.INFO, **fields: object) -> None:
        logger.log(
            level,
            json.dumps(
                {
                    "time": datetime.now(UTC).isoformat(),
                    "level": logging.getLevelName(level),
                    "event": event,
                    "environment": settings.environment,
                    **fields,
                }
            ),
        )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with resources(app):
            emit("started")
            yield
        emit("stopped")

    app = FastAPI(
        title="CitizenPath Canada",
        lifespan=lifespan,
        openapi_url=None if settings.environment == "production" else "/openapi.json",
    )
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(RequestValidationError, invalid_input)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=list(settings.trusted_hosts), www_redirect=False
    )

    @app.middleware("http")
    async def observe(request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = perf_counter()
        request.state.request_id = uuid4().hex
        try:
            response = await call_next(request)
        except Exception:
            # Avoid forwarding raw exception messages or tracebacks to server logs.
            response = failure(request, 500, "internal_error", "Unexpected server error.")
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        emit(
            "request",
            logging.ERROR if response.status_code >= 500 else logging.INFO,
            route=getattr(request.scope.get("route"), "path", "unmatched"),
            status=response.status_code,
            request_id=request.state.request_id,
            elapsed_ms=round((perf_counter() - start) * 1000, 2),
        )
        return response

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready")
    async def ready(request: Request) -> Response:
        if await request.app.state.check_database():
            return JSONResponse({"status": "ok"})
        return failure(request, 503, "unavailable", "Service unavailable.")

    return app
