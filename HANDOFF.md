# ZeroScript handoff (2026-12-15)

## Goal and status
Ship the PRD's P0 journey in an 8-hour hackathon with two people: **S** (server, Claude Pro) and
**F** (screens, ChatGPT Plus). Repo: https://github.com/Shirivarshini/ZeroScript (public, empty
when checked).

Server task **S1 is built and tested locally, but not committed, pushed or deployed.** Both `main`
and `feat/server-contract` have no commits.

## Where things are
| Place | Holds |
|---|---|
| Main checkout (`ZeroScript/`, branch `main`) | `PRD.md`, `docs/`, F's zip |
| Worktree (`ZeroScript/.worktrees/server-contract/`, branch `feat/server-contract`) | `backend/`, `contracts/`, `fixtures/`, `README.md`, this file |

Each checkout has its own untracked `.gitignore` copy.

## Decisions and why
- **Split by layer** (S server, F screens): the two assistants cannot see each other's work.
- **Trims:** Adaption only if the event rule requires it; one database rule instead of
  idempotency records; plain pharmacist screens. Half the PRD's people.
- **Active version** is the newest published version of an unarchived plan: publishing is one insert.
- **Duration is not shown to patients** and the **medicine name is not spoken** (design doc, "Gaps").
- **Render root directory stays empty:** the server reads `fixtures/` outside `backend/`.
- **Crashes are caught by a middleware inside CORS,** so the website can read the 500 error.
- **New error code `INTERNAL_ERROR` (500).** `PatchPlan.medications` is limited to 3.

## Completed
- Design doc, implementation plan, F's start-here note (main checkout).
- F's handoff zip, with data format and sample data.
- S1: `/health`, 16 `/api` routes returning fictional sample data, shared error format, CORS,
  data format export, 10 tests, README with run and deploy settings.

## Pending, next step first
1. **Get approval, then commit and push:** `PRD.md`, `docs/`, `.gitignore` to `main` first; then put
   `feat/server-contract` on top of it (it was created as an orphan branch) and push both.
   Everything pushed is public.
2. **Deploy to Render** (settings in `README.md`) and check the public `/health`. S1 is done then.
3. **Send F the changes:** the zip is out of date (see risks). Invite F to the repo.
4. **Hour-0 items:** Supabase, Gemini, ElevenLabs accounts and keys; one Gemini image test and one
   Tamil clip; confirm the three-AI-tool rule; name the Tamil reviewer.
5. **S2:** database, real sign-in, ownership checks, uploads (plan, task S2).

## File paths (checked to exist)
In the main checkout, from this folder:
- `../../PRD.md`
- `../../docs/START-HERE-F.md`
- `../../docs/superpowers/specs/2026-12-14-zeroscript-design.md`
- `../../docs/superpowers/plans/2026-12-14-zeroscript-plan.md`
- `../../ZeroScript-F-handoff.zip`

In the worktree:
- `README.md`, `contracts/openapi.json`, `fixtures/plan_draft.json`
- `backend/app/main.py`, `backend/app/models.py`, `backend/app/errors.py`, `backend/app/auth.py`
- `backend/app/routes/plans.py`, `backend/app/routes/checks.py`, `backend/app/export_openapi.py`
- `backend/tests/test_contract.py`, `backend/requirements.txt`, `backend/.env.example`

## Commands and results
Run from `backend/`:

| Command | Result |
|---|---|
| `python -m pytest` | 10 passed, 1 warning (Starlette deprecates `httpx` in its test client), exit 0 |
| `python -m app.export_openapi` | Exit 0, `contracts/openapi.json` unchanged |
| `python -m uvicorn app.main:app --reload` | Run command from `README.md`; tested without `--reload` |

Also done:
- Fresh virtual environment install of `requirements.txt` and tests (9 of 9, before the crash
  test was added). The first install attempt timed out reaching the package site.
- Browser test from `http://localhost:5173` with a temporary page: pharmacist and patient flows,
  401, 422, 500 and a blocked origin all behaved as expected. Temporary files were removed; no
  repeatable browser test is in the repo.

No type check or lint is configured.

## Known risks and unverified claims
- **All routes are stubs:** any token, plan ID or file is accepted and nothing is saved.
- **F's zip is stale** for the plan (deploy settings, `INTERNAL_ERROR`) and `openapi.json`
  (3-medicine limit). Sample data and F's start-here note are unchanged.
- Render deployment, Linux and `PYTHON_VERSION=3.13.7` there are untested.
- F's setup commands and type generation have not been run.
- Gemini model access and ElevenLabs Tamil output are untested.
- If Adaption must run inside the product, the schedule gets very tight.
- Without a Tamil reviewer by about hour 2, the hour-4 publishing checkpoint will slip.
