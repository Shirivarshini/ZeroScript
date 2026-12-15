from functools import lru_cache
from typing import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase_auth.errors import AuthError, AuthRetryableError

from app.deps import memory_mode, supabase_client
from app.errors import ApiError

bearer = HTTPBearer(auto_error=False)

Verifier = Callable[[str], str]  # access token -> user id

SIGN_IN = "Sign in to continue."


def supabase_verifier(client) -> Verifier:
    def verify(token: str) -> str:
        try:
            response = client.auth.get_user(token)
        except AuthRetryableError:
            raise ApiError(503, "PROVIDER_UNAVAILABLE", "Sign-in check is unavailable.",
                           retryable=True)
        except AuthError:
            raise ApiError(401, "AUTH_REQUIRED", SIGN_IN)
        if not response or not response.user:
            raise ApiError(401, "AUTH_REQUIRED", SIGN_IN)
        return response.user.id

    return verify


@lru_cache
def get_verifier() -> Verifier:
    if memory_mode():
        return lambda token: token  # the token is the user id; local runs only
    return supabase_verifier(supabase_client())


def require_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                 verify: Verifier = Depends(get_verifier)) -> str:
    if credentials is None:
        raise ApiError(401, "AUTH_REQUIRED", SIGN_IN)
    return verify(credentials.credentials)
