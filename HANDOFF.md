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
| S5: audio | Done; passed 19 of 19 with real ElevenLabs. Tamil quality not yet judged |
| S6: publishing, patient view, archive | Done; passed on the real project |
| S7: Show Me | Done; passed on the real project |
| S8: final checks | Scripts written and tried on stand-ins; not run on the real services; deployment and two-laptop check not done |
| F's screen tasks | Status not known here |

The whole server journey now works: upload, read, edit, approve, record, publish, patient view, Show
Me, results, archive. Every `check_*.py` script has passed against the real services (reported by the
user, 2026-12-15).

**Nothing is committed, pushed or deployed.** Neither `main` nor `feat/server-contract` has a commit,
so all work sits only on one computer, under OneDrive. In the worktree, the git index holds S1 to S7; the S8 scripts are unstaged or untracked.
Git trees saved for separate commits, in order:
- S1: `6faff31fa3607ac368e7eb52fe9e3fb61e8e19cd`
- S1 plus S2: `3d64fa3384a6e414f552d44e97b7f5bf89befbd6`
- S1 to S3: `b5004907c4037eb0a93f22a740c1afe0eecc186a`
- S1 to S4: `39b732836ae8b7439af924d964083b0b2a512ebf`
- S1 to S5: `26dc22c10e28eb91798a422cb663806e1b0fadfe`
- S1 to S6: `0c934f42d032c7cd7ebcafb3499b09d5d8c67d8b`
- S1 to S7: `d98028241a5c4611ecacf38b237e7bb443f8ca8e`

The trees are unreferenced, so make the commits within two weeks.

## Where things are
| Place | Holds |
|---|---|
| Main checkout (`ZeroScript/`, branch `main`) | `PRD.md`, `docs/`, F's zip |
| Worktree (`ZeroScript/.worktrees/server-contract/`, branch `feat/server-contract`) | `backend/`, `contracts/`, `fixtures/`, `supabase/`, `README.md`, `tamil-review.md`, this file |
| `audio-samples/` in the worktree | Two real test recordings; ignored by git |

Each checkout has its own untracked `.gitignore` copy.

## Decisions and why
- **Split by layer** (S server, F screens): the two assistants cannot see each other's work.
- **Trims** (half the PRD's people): Adaption only if the event rule requires it; one database rule
  instead of idempotency records; plain pharmacist screens.
- **Active version** is the newest published version of an unarchived plan: publishing is one insert.
- **Duration is not shown to patients** and the **medicine name is not spoken** (design doc, "Gaps").
- **Render root directory stays empty:** the server reads `fixtures/` outside `backend/`.
- **Crashes are caught by a middleware inside CORS,** so the website can read the 500 error.
- **Error code `INTERNAL_ERROR` (500)** was added. `PatchPlan.medications` is limited to 3.
- **The server fails closed:** without Supabase settings, signed-in requests get 503. `APP_MODE=memory`
  is for local runs only.
- **Extraction never fills gaps or trims:** unknown values stay blank, unsupported schedules are
  flagged, and no medicine or more than three is refused.
- **`GEMINI_MODEL=gemini-3.5-flash-lite`:** `gemini-3.8-flash` returned 504 twice (over the 45 s
  limit). Set the same value on Render.
- **The server owns photo IDs and original wording** on save, and clears the identity tick when a
  medicine is renamed or has no photo, so an edit cannot attach or keep an unchecked photo.
- **Audio:** `eleven_multilingual_v2`, voice Sarah (`EXAVITQu4vr4xnSDxMaL`). A recording is reused
  when the sentence and voice match, and needs approval again after any edit. A failed voice request
  is never retried automatically, since it may be billed.
- **Published versions** store file references, not links, and links are signed on every open. An
  archived plan has no patient view and cannot be published again; there is no un-archive.
- **Show Me:** question 1 asks about a time of day (medicine photos plus one decoy); question 2 shows
  the first medicine and asks its time. A wrong answer returns a replay and the choices turned round;
  a second wrong answer returns `help`. The same picture tapped again within 1.5 s counts once. A
  session belongs to one published version (`STALE_VERSION` after a newer one).

## Completed
- Design doc, implementation plan, F's start-here note and handoff zip (main checkout).
- S1 to S7 as above: 17 `/api` routes, all real (none return sample data), shared error format,
  CORS, data format export (`contracts/openapi.json`), database script with row-level security.
- Scripts to start the server and to check S2 to S7 against the real services.
- A review sheet (`tamil-review.md`) with 48 sentences and 7 clips for the Tamil speaker.
- F's zip, rebuilt after S7 with the current data format and a note on server behaviour.

## Pending, next step first
1. **Get approval, then commit and push:** `PRD.md`, `docs/`, `.gitignore` to `main`; then put
   `feat/server-contract` on top of it (it was created as an orphan branch): the seven trees in order,
   then any later files. Everything pushed is public.
2. **Get `tamil-review.md` checked** by a Tamil speaker: the 48 sentences, the 7 clips, and the
   voice (listen to `audio-samples/`). The voice is English-made, so the accent may be a problem;
   ElevenLabs' voice library has Tamil voices and no code change is needed to switch.
3. **After that review, run `scripts/make_clips.py`** to record the clips into
   `frontend/public/clips/`. The `intro` clip must match F's actual pictures.
4. **Delete the old Supabase secret key** if not done: it was pasted into a chat on 2026-12-15.
5. **Deploy to Render** (settings in `README.md`, including the three `ELEVENLABS_*` and two
   `GEMINI_*` values) and check the public `/health`. S1 is done then.
6. **Send F the current files** and invite F to the repo. Tell F (also in the zip's note):
   - Regenerate types: `PlanResponse` and `PlanSummary` have a new `archived` field.
   - `extract` needs a timeout of at least 100 s; running it again replaces medicines and photos.
   - Send new medicines and instructions with `id: ""`; save only when something changed.
   - After any edit every recording needs approving again: ask for each (unchanged ones are free),
     approve each, then publish.
   - Show Me: start a session after publishing; on a wrong answer play `try_again`, then the replay;
     on `help` play the replay, then `ask_pharmacist`; on 409 `STALE_VERSION` start a new session.
7. **Finish S8** (scripts exist; run them, in this order, with the server started by
   `scripts/run_server.py`):
   - `scripts/check_privacy.py` on the real project (privacy of data and files).
   - `scripts/evaluate_extraction.py --model <GEMINI_MODEL> --audio` to write `evaluation-results.md`
     with real numbers; later add `--showme` once people have used Show Me. Do not hand-edit the numbers.
   - After deploying: `scripts/check_deployed.py <server> <website>` from each judging laptop, plus
     `check_supabase.py` and `check_showme.py` with `API_URL` pointing at the deployed server.
   - Clean install: done 2026-12-15 on a copy of the committable files (145 tests pass from
     `requirements.txt` alone).
   - README states plainly that Adaption is not used.
8. **Remaining hour-0 items:** confirm the three-AI-tool rule (decides whether the Adaption experiment
   is needed); name the Tamil reviewer.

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
- `audio-samples/instruction-1.mp3`, `audio-samples/instruction-2.mp3`
- `backend/app/main.py`, `backend/app/models.py`, `backend/app/errors.py`, `backend/app/auth.py`
- `backend/app/deps.py`, `backend/app/access.py`, `backend/app/images.py`, `backend/app/rules.py`
- `backend/app/store.py`, `backend/app/store_supabase.py`, `backend/app/extraction.py`
- `backend/app/review.py`, `backend/app/scripts_ta.py`, `backend/app/voice.py`,
  `backend/app/audio.py`, `backend/app/checks.py`, `backend/app/export_openapi.py`
- `backend/app/routes/plans.py`, `backend/app/routes/checks.py`
- `backend/scripts/run_server.py`, `backend/scripts/check_supabase.py`,
  `backend/scripts/check_gemini.py`, `backend/scripts/check_review.py`,
  `backend/scripts/check_audio.py`, `backend/scripts/check_publish.py`,
  `backend/scripts/check_showme.py`, `backend/scripts/check_privacy.py`,
  `backend/scripts/check_deployed.py`, `backend/scripts/evaluate_extraction.py`,
  `backend/scripts/make_clips.py`,
  `backend/scripts/tamil_review.py`
- `backend/tests/conftest.py`, `backend/tests/test_contract.py`, `backend/tests/test_plans.py`,
  `backend/tests/test_store_supabase.py`, `backend/tests/test_extraction.py`,
  `backend/tests/test_review.py`, `backend/tests/test_audio.py`,
  `backend/tests/test_publish.py`, `backend/tests/test_checks.py`
- `backend/requirements.txt`, `backend/.env.example`

## Commands and results
Run from `backend/`; `.venv/Scripts/python.exe` is the Python with the libraries installed.

| Command | Result |
|---|---|
| `python -m pytest` | 145 passed, 46 library deprecation warnings, exit 0 |
| `python -m app.export_openapi` | Exit 0, `contracts/openapi.json` unchanged |
| `python scripts/run_server.py` | Serves on `http://127.0.0.1:8000`; fails if an old server holds the port |
| `python scripts/tamil_review.py` | Writes `tamil-review.md` with 48 sentences and 7 clips |
| `python scripts/check_supabase.py` | 5 of 5 `PASS` on the real project (user's screenshot) |
| `python scripts/check_gemini.py` | All `PASS`, both medicines read correctly (user's screenshot) |
| `python scripts/check_review.py` | 12 of 12 `PASS` on the real project (user's screenshot) |
| `python scripts/check_audio.py` | 19 of 19 `PASS` on the real services (user's screenshot) |
| `python scripts/check_publish.py` | All `PASS` on the real project (user's report) |
| `python scripts/check_showme.py` | All `PASS` on the real project (user's report) |
| `python scripts/make_clips.py` | Passed against a local stand-in only; not run for real |
| Clean install from `requirements.txt` in a fresh copy | Installed, 145 passed, data format unchanged, server started on the README's memory-mode command |
| `check_privacy.py`, `evaluate_extraction.py`, `check_deployed.py` | Tried on stand-ins only (privacy failed on an insecure stand-in and passed on a secure one, as intended) |

Browser tests in memory mode with stand-ins (2026-12-15) covered extraction, review, audio,
publishing and Show Me (35 steps), including every provider failure, double taps and stale versions;
all behaved as expected. No repeatable browser test is in the repo. No type check or lint is
configured.

## Known risks and unverified claims
- **Tamil sentences, clips and voice are unreviewed.** The sentences and clips were drafted by the
  assistant, and nobody who speaks Tamil has listened to the audio.
- Gemini accuracy rests on one clean, computer-drawn prescription. Handwriting and photos are
  untested.
- After each edit the pharmacist must re-approve every recording (per the PRD); this is tedious unless
  F's screen offers one "check recordings" step.
- Snapshots keep pointing at the stored photo and audio files, so those files must never be deleted.
- Two Show Me answers arriving at the same instant are read from the same state; the browser test
  showed they count once, but this rests on one patient using one device.
- The live project got its table permissions from a separate `grant` statement. The corrected
  `001_init.sql` has not been run from scratch on a new project.
- Render deployment, Linux and `PYTHON_VERSION=3.13.7` there are untested.
- F's setup commands and type generation have not been run, and F's screens are unseen.
- **Adaption is not integrated.** The README says so. If the event requires three live AI tools, that
  requirement is unmet.
- The measured results will rest on typed, computer-drawn English prescriptions and 24 samples.
- Without a Tamil reviewer by about hour 2, the hour-4 publishing checkpoint will slip.
