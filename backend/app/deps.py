"""Chooses real or in-memory services. APP_MODE=memory is for local runs only."""
import os
from functools import lru_cache

from supabase import Client, create_client

from app.errors import ApiError
from app.store import MemoryStore, Store
from app.store_supabase import SupabaseStore


def memory_mode() -> bool:
    return os.getenv("APP_MODE") == "memory"


def supabase_client() -> Client:
    url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise ApiError(503, "PROVIDER_UNAVAILABLE", "The server is not set up yet.", retryable=True)
    return create_client(url, key)


@lru_cache
def get_store() -> Store:
    return MemoryStore() if memory_mode() else SupabaseStore(supabase_client())
