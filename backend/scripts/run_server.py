"""Starts the server against Supabase and Gemini, asking for the settings it lacks.

    python scripts/run_server.py

Keys are typed hidden and are kept only for as long as the server runs.
"""
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import uvicorn
from google import genai
from supabase import create_client


def stop(message: str) -> None:
    print(f"\nNot started: {message}")
    sys.exit(1)


def looks_like_url(value: str) -> bool:
    return value.startswith(("https://", "http://127.0.0.1")) and " " not in value


def key_problem(value: str) -> str | None:
    if value.startswith("sb_publishable_"):
        return "that is the public key. Use the secret (service_role) key."
    if len(value) < 20 or " " in value:
        return "the key looks incomplete. Try pasting it again."
    return None


def choose_model(key: str) -> str:
    """Lists the models this key can use, so no model name has to be guessed."""
    try:
        client = genai.Client(api_key=key)  # keep it referenced: it closes when discarded
        names = [m.name.removeprefix("models/") for m in client.models.list()
                 if "generateContent" in (m.supported_actions or [])]
    except Exception as error:  # report a bad key or network, then stop
        stop(f"Gemini did not accept the key or could not be reached ({error}).")
    names = [name for name in names if name.startswith("gemini")]
    print("Models for this key:\n  " + "\n  ".join(names))
    model = input("Model to use (copy one; it must read images): ").strip()
    if model not in names:
        stop("that name is not in the list.")
    return model


def set_up_gemini() -> None:
    key = os.getenv("GEMINI_API_KEY", "")
    if len(key) < 20 or " " in key:
        key = getpass.getpass("Gemini API key (Enter to skip; nothing will show): ").strip()
    if not key:
        print("No Gemini key: prescriptions must be entered by hand.")
        return
    model = os.getenv("GEMINI_MODEL") or choose_model(key)
    os.environ.update(GEMINI_API_KEY=key, GEMINI_MODEL=model)


def main() -> None:
    url = os.getenv("SUPABASE_URL", "")
    if not looks_like_url(url):
        if url:
            print("Ignoring the SUPABASE_URL saved in this terminal: it is not a web address.")
        url = input("Supabase project URL: ").strip()
    if not looks_like_url(url):
        stop("the project URL should look like https://<project>.supabase.co")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if key_problem(key):
        if key:
            print("Ignoring the server key saved in this terminal.")
        key = getpass.getpass("Server key (paste with right-click; nothing will show): ").strip()
    if key_problem(key):
        stop(key_problem(key))

    try:
        client = create_client(url, key)
        client.table("plans").select("id").limit(1).execute()
        if client.storage.get_bucket("private").public:
            stop("the 'private' storage bucket is public. Make it private.")
    except Exception as error:  # report any setup problem, then stop
        stop(f"Supabase did not answer as expected ({error}).\n"
             "Check the URL and key, and that supabase/migrations/001_init.sql has been run.")

    os.environ.update(SUPABASE_URL=url, SUPABASE_SERVICE_ROLE_KEY=key)
    os.environ.pop("APP_MODE", None)
    print("Database and private bucket found.")
    set_up_gemini()
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.getenv("PORT", "8000")))


if __name__ == "__main__":
    main()
