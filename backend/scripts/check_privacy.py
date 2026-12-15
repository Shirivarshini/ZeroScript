"""Checks that prescriptions, photos and recordings stay private, on the real project.

    python scripts/check_privacy.py

Start the server with scripts/run_server.py first. Needs SUPABASE_URL and SUPABASE_ANON_KEY (or you
are asked) and the pharmacist's sign-in. Leaves one test plan behind.
"""
import getpass
import io
import os
import re

import httpx
from PIL import Image
from postgrest import APIError
from storage3.exceptions import StorageApiError
from supabase import create_client

from check_supabase import check, setting

TABLES = ["plans", "assets", "audio_assets", "verifications", "published_versions", "check_sessions"]
BUCKET = "private"


def sees_rows(client, table) -> bool:
    """True only if the table hands rows to this client. Only a refusal from the database counts as
    private: a network or key problem is allowed to stop the check instead of passing it."""
    try:
        return bool(client.table(table).select("*").limit(5).execute().data)
    except APIError:
        return False


def not_served(response: httpx.Response) -> bool:
    return response.status_code >= 400


def main() -> None:
    url, anon = setting("SUPABASE_URL").rstrip("/"), setting("SUPABASE_ANON_KEY")
    api = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
    email = input("Pharmacist email: ").strip()
    password = getpass.getpass("Password (not shown): ")
    user = create_client(url, anon)
    session = user.auth.sign_in_with_password({"email": email, "password": password}).session
    check("sign in", session is not None, "no session returned")
    stranger = create_client(url, anon)  # the public key alone, nobody signed in

    image = io.BytesIO()
    Image.new("RGB", (64, 64), "gray").save(image, "PNG")
    with httpx.Client(base_url=api, timeout=60,
                      headers={"Authorization": f"Bearer {session.access_token}"}) as server:
        created = server.post("/api/plans", json={"reference_code": "PRIVACY-CHECK"})
        check("create a plan through the server", created.status_code == 201, created.text)
        plan_id = created.json()["plan"]["id"]
        uploaded = server.post(f"/api/plans/{plan_id}/source", data={"expected_revision": "1"},
                               files={"file": ("p.png", image.getvalue(), "image/png")})
        check("upload an image through the server", uploaded.status_code == 200, uploaded.text)
        link = server.get(f"/api/plans/{plan_id}").json()["source_url"]

        for table in TABLES:
            check(f"{table}: nothing visible with only the public key", not sees_rows(stranger, table))
        for table in TABLES:
            check(f"{table}: nothing visible even when signed in", not sees_rows(user, table))

        try:
            user.table("plans").update({"reference_code": "CHANGED"}).eq("id", plan_id).execute()
        except APIError:
            pass   # refused, which is what we want; the server's copy is checked below
        kept = server.get(f"/api/plans/{plan_id}").json()["plan"]["reference_code"]
        check("the owner cannot change a plan around the server", kept == "PRIVACY-CHECK", kept)

    match = re.search(r"/object/sign/(?P<bucket>[^/]+)/(?P<path>[^?]+)\?", link)
    check("the image link points at the private bucket", bool(match) and match["bucket"] == BUCKET, link)
    path = match["path"]
    with httpx.Client(timeout=60) as web:
        check("the signed link works", web.get(link).status_code == 200)
        check("the same file without its signature is refused",
              not_served(web.get(f"{url}/storage/v1/object/{BUCKET}/{path}")))
        check("it is not served as public",
              not_served(web.get(f"{url}/storage/v1/object/public/{BUCKET}/{path}")))
        key = {"apikey": anon, "Authorization": f"Bearer {anon}"}
        check("the public key cannot fetch it",
              not_served(web.get(f"{url}/storage/v1/object/{BUCKET}/{path}", headers=key)))
        signed_in = {"apikey": anon, "Authorization": f"Bearer {session.access_token}"}
        check("even the signed-in pharmacist cannot fetch it directly",
              not_served(web.get(f"{url}/storage/v1/object/{BUCKET}/{path}", headers=signed_in)))

    for who, client in (("with only the public key", stranger), ("when signed in", user)):
        try:
            listed = client.storage.from_(BUCKET).list()
        except StorageApiError:
            listed = []
        check(f"the bucket cannot be listed {who}", not listed, str(listed)[:100])

    print("\nNot checked here: a second account reading this plan (covered by the automated tests).")


if __name__ == "__main__":
    main()
