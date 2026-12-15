"""Fictional sample responses served until the real routes replace them (S2 to S7)."""
import json

from app.config import FIXTURES


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))
