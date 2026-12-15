import logging

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.models import ErrorBody, ErrorResponse
from app.store import StaleRevision

logger = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str,
                 field_ids: list[str] | None = None, retryable: bool = False):
        super().__init__(message)
        self.status = status
        self.body = ErrorBody(code=code, message=message,
                              field_ids=field_ids or [], retryable=retryable)


def _respond(status: int, body: ErrorBody) -> JSONResponse:
    return JSONResponse(ErrorResponse(error=body).model_dump(), status_code=status)


def add_error_handlers(app: FastAPI) -> None:
    """Call before adding CORS, so CORS wraps these and the website can read a 500."""

    # A middleware, not an exception handler: handlers for Exception run outside CORS.
    @app.middleware("http")
    async def unexpected_error(request: Request, call_next):
        try:
            return await call_next(request)
        except httpx.TransportError:
            logger.exception("Service unreachable on %s %s", request.method, request.url.path)
            return _respond(503, ErrorBody(code="PROVIDER_UNAVAILABLE", retryable=True,
                                           message="A service is unavailable. Try again."))
        except Exception:
            logger.exception("Unhandled error on %s %s", request.method, request.url.path)
            return _respond(500, ErrorBody(code="INTERNAL_ERROR", retryable=True,
                                           message="Something went wrong. Try again."))

    @app.exception_handler(StaleRevision)
    async def stale(request: Request, exc: StaleRevision):
        return _respond(409, ErrorBody(code="STALE_REVISION",
                                       message="This plan changed. Reload and try again."))

    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError):
        return _respond(exc.status, exc.body)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        fields = [".".join(str(part) for part in e["loc"][1:]) for e in exc.errors()]
        return _respond(422, ErrorBody(code="INVALID_INPUT", message="Check the highlighted fields.",
                                       field_ids=[f for f in fields if f]))

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        code = "NOT_FOUND" if exc.status_code == 404 else "INVALID_INPUT"
        return _respond(exc.status_code, ErrorBody(code=code, message=str(exc.detail)))
