from fastapi import APIRouter, Depends

from app.auth import require_user
from app.models import ErrorResponse

ERRORS = {code: {"model": ErrorResponse} for code in (401, 403, 404, 409, 413, 422, 429, 503)}


def api_router() -> APIRouter:
    return APIRouter(prefix="/api", dependencies=[Depends(require_user)], responses=ERRORS)
