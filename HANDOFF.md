# ZeroScript handoff (2026-12-15)

## Goal and status
Ship the PRD's P0 journey in an 8-hour hackathon with two people: **S** (server, Claude Pro) and
**F** (screens, ChatGPT Plus). Repo: https://github.com/Shirivarshini/ZeroScript (public, empty when
checked).

| Task | State |
|---|---|
| S1: server skeleton, data format, sample data | Built; not deployed |
| S2: database, sign-in, ownership, uploads | Done; passed against the real Supabase project |
| S3 to S8 | Not started |
| F's screen tasks | Status not known here |

**Nothing is committed, pushed or deployed.** Neither `main` nor `feat/server-contract` has a commit.
In the worktree, S1 is staged in the git index and S2 is unstaged or untracked, so they can be
committed separately (commit the index first). The work sits only on one computer, under OneDrive.

## Where things are
| Place | Holds |
|---|---|
| Main checkout (`ZeroScript/`, branch `main`) | `PRD.md`, `docs/`, F's zip |
| Worktree (`ZeroScript/.worktrees/server-contract/`, branch `feat/server-contract`) | `backend/`, `contracts/`, `fixtures/`, `supabase/`, `README.md`, this file |

Each checkout has its own untracked `.gitignore` copy.

## Decisions and why
- **Split by layer** (S server, F screens): the two assistants cannot see each other's work.
- **Trims** (half the PRD's people): Adaption only if the event rule requires it; one database rule
  instead of idempotency records; plain pharmacist screens.
- **Active version** is the newest published version of an unarchived plan: publishing is one insert.
- **Duration is not shown to patients** and the **medicine name is not spoken** (design doc, "Gaps").
- **Render root directory stays empty:** the server reads `fixtures/` outside `backend/`.
- **Crashes are caught by a middleware inside CORS,** so the website can read the 500 error.
- **New error code `INTERNAL_ERROR` (500).** `PatchPlan.medications` is limited to 3.
- **The server fails closed:** without Supabase settings, signed-in requests get 503. `APP_MODE=memory`
  is for local runs only.

## Completed
- Design doc, implementation plan, F's start-here note and handoff zip (main checkout).
- S1: `/health`, 16 `/api` routes, shared error format, CORS, data format export, README.
- S2:
  - Supabase token check and plan ownership; create, list and open plans.
  - JPG/PNG uploads up to 5 MB and 40 million pixels, private bucket, one-hour signed links.
  - Saves are refused when based on an old version. Replaced images are kept, for later snapshots.
  - Database script with row-level security and server-only permissions.
  - `scripts/run_server.py` (asks for settings, hides the key) and `scripts/check_supabase.py`.
  - `rules.blocking_issues` pulled forward from S4, so real plans do not look publishable.

## Pending, next step first
1. **Get approval, then commit and push:** `PRD.md`, `docs/`, `.gitignore` to `main`; then put
   `feat/server-contract` on top of it (it was created as an orphan branch), S1 index first, then S2.
   Everything pushed is public.
2. **Delete the old Supabase secret key** if not done: it was pasted into a chat on 2026-12-15.
3. **Deploy to Render** (settings in `README.md`) and check the public `/health`. S1 is done then.
4. **Send F the current files** and invite F to the repo. Tell F: on a real plan, routes not yet
   built still return the demo plan's data, so stay on sample data for those.
5. **Hour-0 items:** Gemini and ElevenLabs keys; one Gemini image test and one Tamil clip; confirm
   the three-AI-tool rule; name the Tamil reviewer.
6. **S3:** extraction with Gemini (plan, task S3).

Optional: add an empty `APP_MODE=` line to `backend/.env.example` by hand (a permission rule blocks
the assistant from reading that file).

## File paths (checked to exist)
In the main checkout, relative to this file's folder:
- `../../PRD.md`
- `../../docs/START-HERE-F.md`
- `../../docs/superpowers/specs/2026-12-14-zeroscript-design.md`
- `../../docs/superpowers/plans/2026-12-14-zeroscript-plan.md`
- `../../ZeroScript-F-handoff.zip`

In the worktree:
- `README.md`, `contracts/openapi.json`, `fixtures/plan_draft.json`
- `supabase/migrations/001_init.sql`
- `backend/app/main.py`, `backend/app/models.py`, `backend/app/errors.py`, `backend/app/auth.py`
- `backend/app/deps.py`, `backend/app/access.py`, `backend/app/images.py`, `backend/app/rules.py`
- `backend/app/store.py`, `backend/app/store_supabase.py`, `backend/app/export_openapi.py`
- `backend/app/routes/plans.py`, `backend/app/routes/checks.py`
- `backend/scripts/run_server.py`, `backend/scripts/check_supabase.py`
- `backend/tests/conftest.py`, `backend/tests/test_contract.py`, `backend/tests/test_plans.py`,
  `backend/tests/test_store_supabase.py`
- `backend/requirements.txt`, `backend/.env.example`

## Commands and results
Run from `backend/`; `.venv/Scripts/python.exe` is the Python with the libraries installed.

| Command | Result |
|---|---|
| `python -m pytest` | 50 passed, 13 library deprecation warnings, exit 0 |
| `python -m app.export_openapi` | Exit 0, `contracts/openapi.json` unchanged |
| `python scripts/run_server.py` | Serves on `http://127.0.0.1:8000` once settings are accepted |
| `python scripts/check_supabase.py` | 5 of 5 `PASS` on the real project (user's screenshot, 2026-12-15) |

Browser test in memory mode from `http://localhost:5173`: create, upload, replace, stale save, bad
files, other account, no sign-in and a blocked origin all behaved as expected. No repeatable browser
test is in the repo. No type check or lint is configured.

## Known risks and unverified claims
- **Stubs:** extract, save, approve, audio, publish, patient view and Show Me return sample data.
  Audio approval and answer routes do not check ownership yet (S5, S7).
- A new real plan cannot get medicines until extraction (S3) or saving (S4) is built, so medicine
  photo upload is covered by automated tests only.
- The live project got its table permissions from a separate `grant` statement. The corrected
  `001_init.sql` has not been run from scratch on a new project.
- **F's zip is stale** for the plan (deploy settings, `INTERNAL_ERROR`) and `openapi.json`
  (3-medicine limit).
- Render deployment, Linux and `PYTHON_VERSION=3.13.7` there are untested.
- F's setup commands and type generation have not been run.
- Gemini model access and ElevenLabs Tamil output are untested.
- If Adaption must run inside the product, the schedule gets very tight.
- Without a Tamil reviewer by about hour 2, the hour-4 publishing checkpoint will slip.
