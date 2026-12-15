"""Checks a deployed server from the outside, with no sign-in and no credit used.

    python scripts/check_deployed.py https://<server> https://<website>

Run it from each laptop that will be used at judging. The first request also shows how long a
sleeping free-tier server takes to wake.
"""
import sys
import time

import httpx

from check_supabase import check


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("usage: python scripts/check_deployed.py <server address> <website address>")
    api, site = sys.argv[1].rstrip("/"), sys.argv[2].rstrip("/")
    with httpx.Client(base_url=api, timeout=90) as server:
        started = time.monotonic()
        health = server.get("/health")
        woke = time.monotonic() - started
        check("server is up", health.status_code == 200 and health.json() == {"ok": True}, health.text)
        print(f"     first answer took {woke:.1f} s" + ("  (it was asleep: wake it before judging)" if woke > 5 else ""))
        again = time.monotonic()
        server.get("/health")
        print(f"     next answer took {time.monotonic() - again:.2f} s")

        refused = server.get("/api/plans")
        check("no sign-in is refused", refused.status_code == 401
              and refused.json()["error"]["code"] == "AUTH_REQUIRED", refused.text)
        forged = server.get("/api/plans", headers={"Authorization": "Bearer forged.token.value"})
        check("a forged token is refused", forged.status_code == 401, forged.text)
        missing = server.get("/api/not-a-route", headers={"Authorization": "Bearer x"})
        check("errors use the agreed format", "error" in missing.json()
              and set(missing.json()["error"]) == {"code", "message", "field_ids", "retryable"}, missing.text)

        def preflight(origin):
            return server.options("/api/plans", headers={
                "Origin": origin, "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type"})

        allowed = preflight(site)
        check("the website may call the server",
              allowed.headers.get("access-control-allow-origin") == site,
              f"answered {allowed.status_code}, origin header {allowed.headers.get('access-control-allow-origin')}")
        other = preflight("https://example.com")
        check("another website may not",
              other.headers.get("access-control-allow-origin") is None, str(other.headers))
        docs = server.get("/docs")
        print(f"     /docs is {'open' if docs.status_code == 200 else 'closed'}"
              " (it lists the routes, which is fine for this project)")


if __name__ == "__main__":
    main()
