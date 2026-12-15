# ZeroScript implementation plan

Sources: `PRD.md` (behaviour) and `docs/superpowers/specs/2026-12-14-zeroscript-design.md` (changes).
**S** = server owner (Claude Pro). **F** = screens owner (ChatGPT Plus). Times are hours from start.

**Stack:** React, TypeScript, Vite, Tailwind, Vercel. Python, FastAPI, Pydantic, Render. Supabase
(Auth, Postgres, private Storage). Gemini, ElevenLabs.

## How to use this plan

Do tasks in order, one branch and one pull request per task, merge as soon as "Done when" passes.

**Paste to Claude Code (S), in the repo:**
> Read PRD.md, the design doc and docs/superpowers/plans/2026-12-14-zeroscript-plan.md. Do task S_
> only. Stay inside backend/, supabase/, contracts/, fixtures/*.json and frontend/public/clips/.
> Follow the Contract section exactly. Write the test first where there is logic. Run it, then report
> changed files and anything unresolved. Ask before committing or pushing.

**Paste to ChatGPT (F):**
> Read PRD.md, the design doc and the plan (attached or in the repo). Do task F_ only. Stay inside
> frontend/ and fixtures/assets/. Use the generated types in src/types/api.ts and never hand-write
> API types. Run `npm.cmd run build` and report changed files and anything unresolved.

If your ChatGPT cannot open the repo, attach the plan, `api.ts` and the files the task touches.

If someone hits a usage limit, the other takes the next unstarted task. Tasks need no chat history.

## Layout
```
backend/app/{main.py,config.py,auth.py,models.py,rules.py,store.py,store_supabase.py,
             extraction.py,voice.py,scripts_ta.py,export_openapi.py,routes/}
backend/tests/          contracts/openapi.json      supabase/migrations/001_init.sql
fixtures/{plan_draft.json,patient_view.json,check.json,assets/}
frontend/src/{api,types,components,pharmacist,patient}   frontend/public/{clips,mock}
```

## Hour 0 to 0:30, together
- [ ] Create the GitHub repo. Commit `PRD.md`, `docs/`, a `.gitignore` covering `.env`,
      `node_modules`, `.venv`.
- [ ] Create Supabase (private bucket `private`, one pharmacist user), Vercel, Render, Gemini and
      ElevenLabs accounts and keys.
- [ ] Send one image to the chosen Gemini model. Make one Tamil clip. Note both model IDs.
- [ ] Confirm the three-AI-tool rule. If Adaption must run live, test its access now.
- [ ] Name the Tamil reviewer and ask when they are free (needed around hour 2).

---

## Contract

`backend/app/models.py` (S creates it in S1 from this):

```python
from typing import Literal
from pydantic import BaseModel, Field

TimePeriod = Literal["morning", "afternoon", "night"]
MealRelation = Literal["before_food", "with_food", "after_food", "unspecified", "needs_review"]
Status = Literal["draft", "review_required", "verified", "audio_pending",
                 "ready_to_publish", "published"]

class Instruction(BaseModel):
    id: str
    quantity: int | None = Field(default=None, ge=1, le=2)
    unit: Literal["tablet", "capsule"] | None = None
    time_period: TimePeriod | None = None
    meal_relation: MealRelation = "needs_review"
    spoken_script: str | None = None
    review_issues: list[str] = []

class Medication(BaseModel):
    id: str
    source_text: str = ""
    medicine_name: str | None = None
    package_photo_id: str | None = None
    identity_verified: bool = False
    duration_text: str | None = None
    instructions: list[Instruction] = []
    review_issues: list[str] = []

class PlanDraft(BaseModel):
    id: str
    reference_code: str
    draft_revision: int = 1
    status: Status = "draft"
    language: str = "ta"
    timezone: str = "Asia/Kolkata"
    source_file_id: str | None = None
    medications: list[Medication] = Field(default=[], max_length=3)
    review_issues: list[str] = []

class BlockingIssue(BaseModel):
    code: str
    field_id: str

class AudioAsset(BaseModel):
    id: str
    instruction_id: str
    draft_revision: int
    script_hash: str
    provider: str
    status: Literal["generated", "approved", "failed"]
    url: str | None = None

class PlanResponse(BaseModel):
    plan: PlanDraft
    blocking_issues: list[BlockingIssue]
    source_url: str | None = None
    package_urls: dict[str, str] = {}   # package_photo_id -> signed URL
    audio: list[AudioAsset] = []
    published_version: int | None = None

class PlanSummary(BaseModel):
    id: str
    reference_code: str
    status: Status
    draft_revision: int
    published_version: int | None = None

class PatientInstruction(BaseModel):
    id: str
    quantity: int
    unit: Literal["tablet", "capsule"]
    time_period: TimePeriod
    meal_relation: MealRelation
    audio_url: str

class PatientMedication(BaseModel):
    id: str
    package_photo_url: str
    instructions: list[PatientInstruction]

class PatientView(BaseModel):          # no names, no text
    version_id: str
    version_number: int
    medications: list[PatientMedication]

class Choice(BaseModel):
    id: str
    image_url: str | None = None       # package question
    time_period: TimePeriod | None = None  # time question

class Question(BaseModel):
    id: str
    kind: Literal["package", "time"]
    prompt_clip: str                   # file name in /clips without .mp3
    shown_image_url: str | None = None # time question only
    choices: list[Choice]

class CheckSession(BaseModel):
    session_id: str
    version_id: str
    questions: list[Question]

class Answer(BaseModel):
    question_id: str
    choice_id: str

class AnswerResult(BaseModel):
    outcome: Literal["correct", "retry", "help"]
    attempt: int
    replay_audio_url: str | None = None
    choices: list[Choice] | None = None    # rearranged, on retry

class QuestionResult(BaseModel):
    kind: Literal["package", "time"]
    first_attempt_correct: bool
    attempts: int
    needed_help: bool

class SessionResult(BaseModel):
    session_id: str
    version_number: int
    started_at: str
    completed_at: str | None = None
    questions: list[QuestionResult]
```

All routes need `Authorization: Bearer <Supabase access token>` except `/health`.

| Route | Request | Response |
|---|---|---|
| `GET /health` | none | `{"ok": true}` |
| `GET /api/plans` | none | `PlanSummary[]` |
| `POST /api/plans` | `{reference_code}` | 201 `PlanResponse` |
| `GET /api/plans/{id}` | none | `PlanResponse` |
| `POST /api/plans/{id}/source` | multipart `file`, `expected_revision` | `PlanResponse` |
| `POST /api/plans/{id}/package-photo` | multipart `file`, `medication_id`, `expected_revision` | `PlanResponse` |
| `POST /api/plans/{id}/extract` | `{expected_revision}` | `PlanResponse` |
| `PATCH /api/plans/{id}` | `{expected_revision, medications}` | `PlanResponse` |
| `POST /api/plans/{id}/verify` | `{expected_revision}` | `PlanResponse` |
| `POST /api/plans/{id}/audio` | `{expected_revision, instruction_id}` | `AudioAsset` |
| `POST /api/audio/{audio_id}/approve` | `{expected_revision}` | `AudioAsset` |
| `POST /api/plans/{id}/publish` | `{expected_revision}` | `{version_number}` |
| `GET /api/plans/{id}/patient` | none | `PatientView` |
| `POST /api/plans/{id}/checks` | none | 201 `CheckSession` |
| `POST /api/checks/{session_id}/answers` | `Answer` | `AnswerResult` |
| `GET /api/plans/{id}/checks` | none | `SessionResult[]` |
| `POST /api/plans/{id}/archive` | none | `{"archived": true}` |

Errors: `{"error": {"code, message, field_ids, retryable}}`. Codes: `AUTH_REQUIRED` 401,
`FORBIDDEN` 403, `NOT_FOUND` 404, `STALE_REVISION` 409, `STALE_VERSION` 409, `FILE_TOO_LARGE` 413,
`INVALID_INPUT` 422, `REVIEW_REQUIRED` 422, `RATE_LIMITED` 429, `INTERNAL_ERROR` 500, `PROVIDER_UNAVAILABLE` 503.
FastAPI's default validation errors must be rewrapped into this shape.

Fixed clips in `frontend/public/clips/`: `intro`, `q_package_morning`, `q_package_afternoon`,
`q_package_night`, `q_time`, `try_again`, `ask_pharmacist` (all `.mp3`). Decoy image:
`frontend/public/decoy-package.png`, returned as `/decoy-package.png`.

---

## Server tasks

### S1 (0:30 to 1:00): contract, fixtures, deploy
- [ ] `models.py` as above; `main.py` with `/health`, CORS from `ALLOWED_ORIGINS`, error handlers.
- [ ] Declare every route in the table with its models, returning fixture data.
      `export_openapi.py` writes `app.openapi()` to `contracts/openapi.json`.
- [ ] Write `fixtures/plan_draft.json` (PRD 13), `patient_view.json`, `check.json`.
- [ ] Deploy to Render: leave the root directory empty (the server reads `fixtures/`), build
      `pip install -r backend/requirements.txt`, start
      `uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT`.

**Done when:** the public `/health` answers and `openapi.json` is merged. **Tell F.**

### S2 (1:00 to 1:30): store, auth, uploads
- [ ] `001_init.sql`: tables `plans` (owner_id, reference_code, draft jsonb, draft_revision,
      approved_revision, archived_at), `assets`, `audio_assets`, `verifications`,
      `published_versions` (unique `(plan_id, draft_revision)`, unique `(plan_id, version_number)`),
      `check_sessions`. Enable row-level security with no policies, so only the server key reads.
- [ ] `store.py`: one `Store` interface with an in-memory version for tests; `store_supabase.py` for
      real use. Every draft write is one conditional update
      `where id = ? and draft_revision = expected`; no row updated means `STALE_REVISION`.
- [ ] `auth.py`: verify the token with Supabase `auth.get_user`; check plan owner on every access.
- [ ] Upload routes: JPG/PNG only, 5 MB max, open with Pillow to check contents, private bucket,
      signed URLs valid one hour. A new image raises the revision.
- [ ] Tests: stale revision returns 409; another user gets 403; oversized and fake files rejected.

**Done when:** tests pass and an image uploaded on the live server returns a working signed URL.

### S3 (1:30 to 2:00): extraction
- [ ] `extraction.py` using `google-genai`: image bytes plus prompt, JSON response schema,
      model from `GEMINI_MODEL`, timeout, one retry for transient errors.
- [ ] Prompt rules: copy the wording into `source_text`; never guess; leave unknown fields null;
      `meal_relation` is `unspecified` when the text says nothing, `needs_review` when unclear;
      do not turn "twice daily" into times; add `UNSUPPORTED_SCHEDULE` or `UNCLEAR_SOURCE` to the
      medication's `review_issues`.
- [ ] Server assigns all IDs. Reuse a stored result for the same image hash and model.
- [ ] Quota or timeout returns `RATE_LIMITED` / `PROVIDER_UNAVAILABLE`; the draft is untouched.
- [ ] Tests with a faked Gemini client: bad JSON, quota error, stale revision after extraction.

**Done when:** the fixture prescription gives an editable draft on the live server.

### S4 (2:00 to 2:45): review rules
Test first, then `rules.py`:

```python
from app.models import PlanDraft, BlockingIssue

STICKY = {"UNSUPPORTED_SCHEDULE", "UNCLEAR_SOURCE"}  # cleared only by the pharmacist

def blocking_issues(plan: PlanDraft) -> list[BlockingIssue]:
    out: list[BlockingIssue] = []
    def add(code: str, field_id: str) -> None:
        out.append(BlockingIssue(code=code, field_id=field_id))
    if not plan.medications:
        add("NO_MEDICATIONS", "medications")
    for m in plan.medications:
        if not m.medicine_name:
            add("NAME_MISSING", f"{m.id}.medicine_name")
        if not m.package_photo_id:
            add("PHOTO_MISSING", f"{m.id}.package_photo_id")
        if not m.identity_verified:
            add("IDENTITY_REVIEW_REQUIRED", f"{m.id}.identity_verified")
        if not m.instructions:
            add("INSTRUCTIONS_MISSING", f"{m.id}.instructions")
        for code in STICKY & set(m.review_issues):
            add(code, m.id)
        for i in m.instructions:
            base = f"{m.id}.instructions.{i.id}"
            for name in ("quantity", "unit", "time_period", "spoken_script"):
                if not getattr(i, name):
                    add(f"{name.upper()}_MISSING", f"{base}.{name}")
            if i.meal_relation == "needs_review":
                add("MEAL_REVIEW_REQUIRED", f"{base}.meal_relation")
    return out
```

- [ ] `PATCH`: keep existing IDs (a new item arrives with `id: ""` and gets one), raise revision,
      clear approval.
- [ ] Build the script from `scripts_ta.py` after extraction or a save whenever the fields are complete
      and the script is empty, or the fields changed and the script did not.
- [ ] `scripts_ta.py`: Tamil templates for quantity, unit, time, meal. **Reviewer checks them now.**
- [ ] `verify`: 422 `REVIEW_REQUIRED` if anything blocks; else record reviewer and revision.
- [ ] `status` is computed from the stored facts, never set by the client.

**Done when:** an incomplete draft cannot be verified and editing a verified one un-verifies it.

### S5 (2:45 to 3:30): audio
- [ ] `voice.py`: POST `https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}` with
      header `xi-api-key` and body `{text, model_id}`; store the MP3 privately.
- [ ] Require a verified current revision. Script hash = SHA-256 of script, language, voice, model.
      Same plan, instruction and hash reuses the file, moved to the new revision, **unapproved**.
- [ ] Failure returns 503 and changes nothing else.
- [ ] Generate the seven fixed clips into `frontend/public/clips/`. **Reviewer listens.**
- [ ] Tests: reuse calls the provider once; old-revision audio cannot be approved.

### S6 (3:30 to 4:00): publish, patient view, archive
- [ ] Publish: same revision, nothing blocking, verification for this revision, every instruction has
      approved audio with a matching hash. Insert one snapshot (storage paths, not URLs). If one
      already exists for this revision, return its number.
- [ ] Patient view: newest snapshot of a plan that is not archived, with fresh signed URLs.
- [ ] Tests: each gate fails alone; publishing twice gives one snapshot; archived plan is 404.

**Hour 4 gate with F:** review, audio, publish and open the patient view on the live site.

### S7 (4:00 to 5:00): Show Me
Test first, then add to `rules.py`:

```python
def package_question(meds: list[tuple[str, set[str]]]) -> tuple[str, set[str]]:
    """meds: (medication_id, times). Returns the asked time and the correct medication ids."""
    order = ["morning", "afternoon", "night"]
    takers = {t: {mid for mid, times in meds if t in times} for t in order}
    used = [t for t in order if takers[t]]
    asked = next((t for t in used if len(takers[t]) == 1), used[0])
    return asked, takers[asked]

def outcome(attempt: int, correct: bool) -> str:
    if correct:
        return "correct"
    return "retry" if attempt == 1 else "help"
```

- [ ] Package choices: every plan package plus one decoy (`id` `decoy`). Time question: the first
      medicine's photo, three time choices, any of its times is correct.
- [ ] Correct answers stay in `check_sessions`, never in a response.
- [ ] On `retry`, return the choices rotated by one. On `retry` and `help`, return the replay URL.
- [ ] Newer published version or archive returns `STALE_VERSION`. A finished question rejects more
      answers with `INVALID_INPUT`.
- [ ] `GET .../checks` returns first-attempt results, attempts and help flags.

### S8 (5:00 to 6:00): integration and failures
- [ ] Fix what F reports. Try: wrong Gemini key, wrong ElevenLabs key, second account, stale tab,
      archived plan. Run `pytest` and record the result in the README.

---

## Screen tasks

### F1 (0:30 to 1:00): skeleton and deploy
- [ ] `npm.cmd create vite@latest frontend -- --template react-ts`; add Tailwind
      (`tailwindcss @tailwindcss/vite`), `react-router-dom`, `@supabase/supabase-js`, `lucide-react`.
- [ ] Routes: `/login`, `/`, `/plans/:id` (upload, review, audio, publish as steps), `/plans/:id/results`,
      `/patient/:id`, `/patient/:id/check`. Add the Vercel SPA rewrite.
- [ ] `src/api/client.ts`: one typed function per route, adds the token, turns errors into the
      contract shape, 30 s timeout. `VITE_USE_MOCK=true` returns fixture data.
- [ ] After S1: `npx.cmd openapi-typescript ../contracts/openapi.json -o src/types/api.ts`.
- [ ] Deploy to Vercel with root `frontend`.

**Done when (hour 1):** the Vercel page shows a plan fetched from the Render server.

### F2 (1:00 to 1:20): fictional assets
- [ ] `fixtures/assets/`: a typed prescription marked FICTIONAL matching the two PRD medicines, two
      package images of clearly different shape and colour, one decoy. Under 5 MB, JPG or PNG.
- [ ] Copy to `public/mock/`, and the decoy to `public/decoy-package.png`.

### F3 (1:20 to 2:15): sign-in, dashboard, upload, review
Upload and editable fields must work by hour 2; finish the rest after.
- [ ] Supabase sign-in with the seeded account; dashboard lists and creates plans.
- [ ] Upload with preview and processing state, plus "enter manually" (adds an empty medicine).
- [ ] Review: original image beside editable fields, photo upload and identity checkbox per medicine,
      blocking issues shown at their `field_id`. Clearing a sticky flag needs an explicit button.
- [ ] Save sends `expected_revision`; on `STALE_REVISION` offer reload.

### F4 (2:15 to 3:00): audio review and publish
- [ ] Approve plan, then per instruction: script, generate, play, approve. Show the provider.
- [ ] Publish button shows the server's blocking reasons, then "open patient view". If any medicine
      has a duration, show "explain the duration to the patient in person".

### F5 (3:00 to 4:00): patient plan
- [ ] Zero visible text; every control has an `aria-label` and is at least 48 px.
- [ ] Card: package photo, 1 or 2 tablet/capsule drawings, sunrise/sun/moon, meal pictures (nothing
      for `unspecified`), replay button. Cards ordered morning, afternoon, night.
- [ ] Big play button first (browsers need a tap), symbol intro clip, one `<audio>` element for the
      whole app, highlight the playing card, loading and error shown as symbols with retry.
- [ ] Small fixed return icon back to the pharmacist screens.

### F6 (4:00 to 5:00): Show Me and results
- [ ] Spoken prompt from `/clips`, large picture choices, replay-question button.
- [ ] `retry`: play `try_again` then the replay URL, show the rearranged choices.
      `help`: replay, then help symbol and `ask_pharmacist`.
- [ ] Results screen: first answer, attempts, help needed, per session.

**Hour 5 gate:** full journey on the live site, including one wrong answer.

### F7 (5:00 to 6:00): accessibility and devices
- [ ] Contrast, shape as well as colour, the demo device and one phone width.
- [ ] Ask someone who has not seen it what each symbol means; fix confusing ones.

---

## If Adaption is required
Whoever finishes first after hour 4: prepare 20 synthetic text-to-draft examples, keep 5 for
evaluation, record baseline and adapted results, and describe it as an experiment unless it really
runs in the product. Check the rule in hour 0, because a live requirement moves this to hour 1.

## Hours 6 to 8, together
- [ ] 6:00 freeze features. Only defect fixes after this.
- [ ] Redeploy, then run PRD 20's shared deployment check on both laptops.
- [ ] Run the full demo (PRD 25) twice on the presentation device; wake the server first.
- [ ] Record the backup video.
- [ ] Record measured results with sample size (PRD 23) and limitations.
- [ ] README: local setup, deploy steps, what is fictional. Run PRD 28's checklist.
- [ ] Search the repo history for keys before submitting.

## Environment variables
Server: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`,
`ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL_ID`, `ALLOWED_ORIGINS`.
Screens: `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_USE_MOCK`.
