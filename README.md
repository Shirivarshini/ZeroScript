# ZeroScript

Turns a reviewed prescription into a picture and voice medication plan. All data is fictional.
See `PRD.md` and `docs/superpowers/`.

**Status:** server skeleton only. Every route returns sample data and accepts any sign-in token.

## Run the server
```powershell
cd backend; pip install -r requirements.txt
```
```powershell
python -m uvicorn app.main:app --reload
```
Tests: `python -m pytest`. After changing the data format: `python -m app.export_openapi`.

## Deploy the server (Render, web service)
Leave the root directory empty, so the server can read `fixtures/`.

- Build: `pip install -r backend/requirements.txt`
- Start: `uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT`
- Environment: `PYTHON_VERSION=3.13.7`, `ALLOWED_ORIGINS=<website address>,http://localhost:5173`
