import io
import json
from pathlib import Path

import pytest
from PIL import Image

from app.auth import get_verifier
from app.deps import get_store
from app.errors import ApiError
from app.extraction import Extraction, get_extractor
from app.main import app
from app.models import PlanDraft
from app.store import MemoryStore

ROOT = Path(__file__).resolve().parents[2]
USERS = {"test-token": "user-a", "other-token": "user-b"}


def image_bytes(fmt="PNG", size=(8, 8)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, "red").save(out, fmt)
    return out.getvalue()


def verify(token: str) -> str:
    if token not in USERS:
        raise ApiError(401, "AUTH_REQUIRED", "Sign in to continue.")
    return USERS[token]


class OneMedicine:
    def extract(self, data, content_type):
        return Extraction.model_validate({"medications": [{
            "source_text": "FICTIONAL", "medicine_name": "FICTIONAL", "duration_text": None,
            "review_issues": [], "instructions": []}]})


@pytest.fixture(autouse=True)
def store():
    """A fresh in-memory store per test, holding the demo plan owned by user-a."""
    memory = MemoryStore()
    draft = json.loads((ROOT / "fixtures" / "plan_draft.json").read_text(encoding="utf-8"))
    memory.add_plan("user-a", PlanDraft.model_validate(draft))
    app.dependency_overrides[get_store] = lambda: memory
    app.dependency_overrides[get_verifier] = lambda: verify
    app.dependency_overrides[get_extractor] = lambda: OneMedicine()
    yield memory
    app.dependency_overrides.clear()
