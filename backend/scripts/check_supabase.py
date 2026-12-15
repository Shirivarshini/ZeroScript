"""Checks S2 against a real Supabase project, through a running server.

    python scripts/check_supabase.py

Needs SUPABASE_URL and SUPABASE_ANON_KEY (or you are asked), the server running, and the
pharmacist's sign-in, which is typed at the prompt and never stored. Leaves one test plan behind.
"""
import getpass
import io
import os
import sys

import httpx
from PIL import Image
from supabase import create_client


def setting(name: str) -> str:
    return os.getenv(name) or input(f"{name}: ").strip()


def check(label: str, ok: bool, detail: str = "") -> None:
    print("PASS" if ok else "FAIL", label, "" if ok else detail)
    if not ok:
        sys.exit(1)


def sign_in() -> httpx.Client:
    """Returns a client for the running server, signed in as the pharmacist."""
    api = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
    client = create_client(setting("SUPABASE_URL"), setting("SUPABASE_ANON_KEY"))
    email = input("Pharmacist email: ").strip()
    password = getpass.getpass("Password (not shown): ")
    session = client.auth.sign_in_with_password({"email": email, "password": password}).session
    check("sign in", session is not None, "no session returned")
    return httpx.Client(base_url=api, timeout=150,
                        headers={"Authorization": f"Bearer {session.access_token}"})


def main() -> None:
    out = io.BytesIO()
    Image.new("RGB", (64, 64), "teal").save(out, "PNG")
    image = out.getvalue()

    with sign_in() as server:
        created = server.post("/api/plans", json={"reference_code": "SUPABASE-CHECK"})
        check("create plan", created.status_code == 201, created.text)
        plan_id = created.json()["plan"]["id"]
        uploaded = server.post(f"/api/plans/{plan_id}/source", data={"expected_revision": "1"},
                               files={"file": ("check.png", image, "image/png")})
        check("upload image", uploaded.status_code == 200, uploaded.text)
        link = server.get(f"/api/plans/{plan_id}").json()["source_url"]

    fetched = httpx.get(link, timeout=60)
    check("open signed link", fetched.status_code == 200 and fetched.content == image,
          f"status {fetched.status_code}")
    unsigned = httpx.get(link.split("?")[0], timeout=60)
    check("link without its signature is refused", unsigned.status_code >= 400,
          f"status {unsigned.status_code}")


if __name__ == "__main__":
    main()
