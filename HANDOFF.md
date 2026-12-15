# ZeroScript handoff (2026-12-15)

## Goal and status
Ship the PRD's P0 journey in an 8-hour hackathon with two people: **S** (server, Claude Pro) and
**F** (screens, ChatGPT Plus). Repo: https://github.com/Shirivarshini/ZeroScript (public, empty when
checked).

| Task | State |
|---|---|
| S1: server skeleton, data format, sample data | Built; not deployed |
| S2: database, sign-in, ownership, uploads | Done; passed against the real Supabase project |
| S3: Gemini extraction | Done; passed with real Gemini on one test image |
| S4: saving, Tamil sentences, approval | Done; passed on the real project |
| S5 to S8 | Not started |
| F's screen tasks | Status not known here |

**Nothing is committed, pushed or deployed.** Neither `main` nor `feat/server-contract` has a commit,
so all work sits only on one computer, under OneDrive. In the worktree, the git index holds S1 to S3,
and S4 is unstaged or untracked. Git trees saved for separate commits:
- S1: `6faff31fa3607ac368e7eb52fe9e3fb61e8e19cd`
- S1 plus S2: `3d64fa3384a6e414f552d44e97b7f5bf89befbd6`
- S1 to S3: `b5004907c4037eb0a93f22a740c1afe0eecc186a`

The trees are unreferenced, so make the commits within two weeks.

## Where things are
| Place | Holds |
|---|---|
| Main checkout (`ZeroScript/`, branch `main`) | `PRD.md`, `docs/`, F's zip |
| Worktree (`ZeroScript/.worktrees/server-contract/`, branch `feat/server-contract`) | `backend/`, `contracts/`, `fixtures/`, `supabase/`, `README.md`, `tamil-review.md`, this file |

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
- **Extraction never fills gaps or trims:** unknown values stay blank, unsupported schedules are
  flagged, and no medicine or more than three is refused.
- **`GEMINI_MODEL=gemini-3.5-flash-lite`:** `gemini-3.8-flash` returned 504 twice (over the 45 s
  limit). Set the same value on Render.
- **The server owns photo IDs and original wording** on save, and clears the identity tick when a
  medicine is renamed or has no photo, so an edit cannot attach or keep an unchecked photo.

## Completed
- Design doc, implementation plan, F's start-here note and handoff zip (main checkout).
- S1: `/health`, 16 `/api` routes, shared error format, CORS, data format export, README.
- S2: Supabase token check and plan ownership; create, list and open plans; JPG/PNG uploads up to
  5 MB and 40 million pixels with one-hour signed links; refusal of saves based on an old version;
  database script with row-level security.
- S3: the `extract` route, one retry for passing failures, in-memory reuse of results.
- S4: saving (`review.py`), 48 Tamil sentences (`scripts_ta.py`), approval with reviewer records,
  computed `verified` status, and a review sheet for the Tamil speaker.
- Scripts to start the server and check S2, S3 and S4 against the real services.

## Pending, next step first
1. **Get approval, then commit and push:** `PRD.md`, `docs/`, `.gitignore` to `main`; then put
   `feat/server-contract` on top of it (it was created as an orphan branch): the S1 tree, then the
   S1 plus S2 tree, then the S1 to S3 tree, then the working files. Everything pushed is public.
2. **Get `tamil-review.md` checked** by a Tamil speaker, before any audio is approved.
3. **S5:** audio (plan, task S5). Needs an ElevenLabs API key, voice ID and model ID, and one Tamil
   clip test.
4. **Delete the old Supabase secret key** if not done: it was pasted into a chat on 2026-12-15.
5. **Deploy to Render** (settings in `README.md`) and check the public `/health`. S1 is done then.
6. **Send F the current files** and invite F to the repo. Tell F:
   - `extract` needs a timeout of at least 100 s, not the plan's 30 s.
   - Running `extract` again replaces the medicines and their photos, so ask first.
   - Send new medicines and instructions with `id: ""`.
   - Save only when something changed: every save removes approval.
   - Renaming a medicine clears its identity tick.
   - Routes not yet built return the demo plan's data even on a real plan; stay on sample data.
7. **Remaining hour-0 items:** confirm the three-AI-tool rule; name the Tamil reviewer.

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
- `README.md`, `tamil-review.md`, `contracts/openapi.json`, `fixtures/plan_draft.json`
- `supabase/migrations/001_init.sql`
- `backend/app/main.py`, `backend/app/models.py`, `backend/app/errors.py`, `backend/app/auth.py`
- `backend/app/deps.py`, `backend/app/access.py`, `backend/app/images.py`, `backend/app/rules.py`
- `backend/app/store.py`, `backend/app/store_supabase.py`, `backend/app/extraction.py`
- `backend/app/review.py`, `backend/app/scripts_ta.py`, `backend/app/export_openapi.py`
- `backend/app/routes/plans.py`, `backend/app/routes/checks.py`
- `backend/scripts/run_server.py`, `backend/scripts/check_supabase.py`,
  `backend/scripts/check_gemini.py`, `backend/scripts/check_review.py`,
  `backend/scripts/tamil_review.py`
- `backend/tests/conftest.py`, `backend/tests/test_contract.py`, `backend/tests/test_plans.py`,
  `backend/tests/test_store_supabase.py`, `backend/tests/test_extraction.py`,
  `backend/tests/test_review.py`
- `backend/requirements.txt`, `backend/.env.example`

## Commands and results
Run from `backend/`; `.venv/Scripts/python.exe` is the Python with the libraries installed.

| Command | Result |
|---|---|
| `python -m pytest` | 87 passed, 20 library deprecation warnings, exit 0 |
| `python -m app.export_openapi` | Exit 0, `contracts/openapi.json` unchanged |
| `python scripts/run_server.py` | Serves on `http://127.0.0.1:8000`; fails if an old server holds the port |
| `python scripts/tamil_review.py` | Writes `tamil-review.md` with 48 sentences |
| `python scripts/check_supabase.py` | 5 of 5 `PASS` on the real project (user's screenshot) |
| `python scripts/check_gemini.py` | All `PASS`, both medicines read correctly (user's screenshot) |
| `python scripts/check_review.py` | 12 of 12 `PASS` on the real project (user's screenshot) |

Browser tests in memory mode (2026-12-15): extraction with a Gemini stand-in (success, 429, 504,
broken reply, four medicines, late reading) and review (26 steps: manual entry, photos, approval,
its removal by edits, stale saves, access refusals) all behaved as expected. No repeatable browser
test is in the repo. No type check or lint is configured.

## Known risks and unverified claims
- **Tamil sentences are unreviewed** (drafted by the assistant).
- Gemini accuracy rests on one clean, computer-drawn prescription. Handwriting and photos are
  untested.
- **Stubs:** audio, publish, patient view, Show Me and archive return sample data. Audio approval and
  answer routes do not check ownership yet (S5, S7).
- The live project got its table permissions from a separate `grant` statement. The corrected
  `001_init.sql` has not been run from scratch on a new project.
- **F's zip is stale** for the plan (deploy settings, `INTERNAL_ERROR`) and `openapi.json`
  (3-medicine limit).
- Render deployment, Linux and `PYTHON_VERSION=3.13.7` there are untested.
- F's setup commands and type generation have not been run.
- ElevenLabs Tamil output is untested.
- If Adaption must run inside the product, the schedule gets very tight.
- Without a Tamil reviewer by about hour 2, the hour-4 publishing checkpoint will slip.
