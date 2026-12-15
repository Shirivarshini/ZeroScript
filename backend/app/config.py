import os
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"

ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
