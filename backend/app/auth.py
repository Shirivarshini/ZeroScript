from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.errors import ApiError

bearer = HTTPBearer(auto_error=False)


def require_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    """S1 only checks that a token is present. S2 verifies it with Supabase."""
    if credentials is None:
        raise ApiError(401, "AUTH_REQUIRED", "Sign in to continue.")
    return credentials.credentials
