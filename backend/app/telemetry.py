import json
import time
import uuid

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Histogram, generate_latest
from sqlalchemy.exc import SQLAlchemyError

duration = Histogram("opshub_http_seconds", "Request latency", ["route", "status"])


def install(app):
    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Invalid request"}, 422)

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request, exc):
        return JSONResponse({"detail": "Database unavailable"}, 503)

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.middleware("http")
    async def trace(request, call_next):
        start = time.monotonic()
        rid = uuid.uuid4().hex
        write = request.method not in ("GET", "HEAD", "OPTIONS")
        if write and request.headers.get("x-opshub") != "1":
            response = JSONResponse({"detail": "Missing application header"}, 403)
        elif (
            write
            and request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
        ):
            response = JSONResponse(
                {"detail": "Use the OpsHub origin for changes"}, 403
            )
        else:
            try:
                response = await call_next(request)
            except Exception as error:  # noqa: BLE001 - sanitize responses at the HTTP boundary
                print(
                    json.dumps({"id": rid, "error": type(error).__name__}), flush=True
                )
                response = JSONResponse({"detail": "Internal error"}, 500)
        response.headers.update(
            {
                "X-Request-ID": rid,
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "no-store",
                "X-Frame-Options": "DENY",
            }
        )
        route = getattr(request.scope.get("route"), "path", "unknown")
        elapsed = time.monotonic() - start
        duration.labels(route, str(response.status_code)).observe(elapsed)
        print(
            json.dumps(
                {
                    "id": rid,
                    "route": route,
                    "status": response.status_code,
                    "seconds": elapsed,
                }
            ),
            flush=True,
        )
        return response
