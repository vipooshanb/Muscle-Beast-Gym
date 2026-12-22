import logging
import secrets
import time
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.api.deps import DB
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import AppError

log = logging.getLogger("uvicorn.error")
MAX_BODY = 8_000_000  # a slip of 5 MB, as base64, is the biggest thing anyone sends


def _from_elsewhere(request: Request) -> bool:
    """A browser on a website that is neither ours nor on the list."""
    origin = request.headers.get("origin")
    if not origin or request.method in ("GET", "HEAD", "OPTIONS"):
        return False
    return urlsplit(origin).netloc != request.headers.get("host") and origin not in settings.allowed_origins


def create_app() -> FastAPI:
    docs = "/api/docs" if not settings.is_production else None
    app = FastAPI(
        title="Muscle Beast Gym API",
        version="2.0.0",
        docs_url=docs,
        openapi_url="/api/openapi.json" if docs else None,
        redoc_url=None,
    )

    @app.exception_handler(AppError)
    def app_error(_: Request, e: AppError):
        return JSONResponse({"detail": e.message}, e.status_code)

    @app.exception_handler(IntegrityError)
    def integrity_error(_: Request, e: IntegrityError):
        log.warning("Conflict in the database: %s", e.orig)
        return JSONResponse({"detail": "Someone saved the same thing at this moment. Reload and try again."}, 409)

    @app.exception_handler(OperationalError)
    def busy(_: Request, e: OperationalError):
        if e.orig and e.orig.args[0] in (1205, 1213):  # waited too long, or two requests blocked each other
            return JSONResponse({"detail": "The system was busy and saved nothing. Try again."}, 409)
        log.error("Database error", exc_info=e)
        return JSONResponse({"detail": "The server could not do this. Try again in a minute."}, 500)

    @app.middleware("http")
    async def protect_and_time(request: Request, call_next):
        started, id = time.perf_counter(), secrets.token_hex(6)
        if _from_elsewhere(request):
            response = JSONResponse({"detail": "This request came from another website."}, 403)
        elif int(request.headers.get("content-length") or 0) > MAX_BODY:
            response = JSONResponse({"detail": "This is too big to send."}, 413)
        else:
            try:
                response = await call_next(request)
            except Exception:
                log.exception("Request %s failed", id)
                response = JSONResponse({"detail": "The server could not do this. Try again in a minute."}, 500)
        took = (time.perf_counter() - started) * 1000
        # Postman and the browser show these. The id finds the same request in the server log.
        response.headers["X-Request-ID"] = id
        response.headers["Server-Timing"] = f"app;dur={took:.1f}"
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        if response.status_code >= 500 or took > 1000:
            log.warning("%s %s %s %.0f ms (%s)", request.method, request.url.path, response.status_code, took, id)
        return response

    # Added last, so it is the outermost: error replies get the CORS headers too.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,  # for the refresh cookie
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Branch-Id"],
        expose_headers=["X-Request-ID", "Server-Timing"],
        max_age=600,
    )

    @app.get("/api/health", tags=["health"])
    def health(db: DB) -> dict[str, str]:
        """Is the API running, and does it reach the database?"""
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
