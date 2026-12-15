# ZeroScript

Turns a reviewed prescription into a picture and voice medication plan. All data is fictional.
See `PRD.md` and `docs/superpowers/`. Layout: `backend/` (FastAPI server), `frontend/` (React website),
`contracts/openapi.json` (the shared data format), `fixtures/`, `supabase/`.
Hand-off notes: `HANDOFF-backend.md`, `HANDOFF-frontend.md`.

# Frontend
## Progress

- **F1:** React/TypeScript/Vite app, requested routes, Tailwind setup, generated OpenAPI types, typed API client, fixture mode, and Vercel SPA rewrite. The dashboard and plan overview load the fixture.
- **F2:** fictional prescription, two distinct medicine packages, and decoy PNGs in `fixtures/assets/` and `frontend/public/`.
- **F3:** Supabase email/password sign-in, plan creation, prescription preview/upload/extraction, manual entry, editable review fields, package uploads and identity confirmation, field-specific blocking issues, explicit sticky-flag resolution, and stale-revision reload. The fixture flow has been tested; live Supabase and server integration still need credentials and a server URL.
- **F4:** professional plan approval, per-instruction recording generation, full-playback preview before audio approval, publish checks with blocking reasons, an in-person duration reminder, and a patient-view link after publication. Fixture recordings are short preview tones, not spoken instructions; mock publication simulates the workflow only.
- **F5:** text-free patient plan with verified package photos, dose, time and meal symbols, ordered instructions, audio playback and replay, and a return control. The live introduction expects `frontend/public/clips/intro.mp3`, which still needs a reviewed Tamil recording.
- **F6:** Show Me uses spoken prompts, picture choices, replay and retry feedback, and a pharmacist-help screen. Results show first-answer correctness, attempts, help and duration per session. Fixture sessions are held in memory. The live flow needs reviewed clips in `frontend/public/clips/`.
- **F7:** stronger control borders, playback cues, keyboard focus through Show Me, and checks at desktop and 320 px phone widths. The symbol comprehension and real-device checks are described in `docs/F7-usability-check.md` and still need a participant and presentation device.

## Run the website
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Without `VITE_API_BASE_URL` the website uses the included fixtures. For the real server set
`VITE_API_BASE_URL`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` (never the secret/service key) in
a local env file, which stays private. After the server's data format changes run, in `frontend/`:
`npx.cmd openapi-typescript ../contracts/openapi.json -o src/types/api.ts`.
Checks: `npm.cmd run build`, `npm.cmd run lint`, `npm.cmd run test:e2e`. `npm.cmd run fixtures:audio`
regenerates fixture audio. Deploy to Vercel with root `frontend` (it has an SPA rewrite); then set the
server's `ALLOWED_ORIGINS` to the Vercel address.

# Backend
## Run the server
```powershell
cd backend; pip install -r requirements.txt
```
Without Supabase (data is lost on restart, and the token you send is used as the user id). Never set
`APP_MODE` on the deployed server:
```powershell
$env:APP_MODE="memory"; python -m uvicorn app.main:app --reload
```
Tests: `python -m pytest`. After changing the data format: `python -m app.export_openapi`.

## Set up Supabase (once)
1. Run `supabase/migrations/001_init.sql` in the SQL editor. It also creates the private bucket.
2. Add one pharmacist user under Authentication.
3. Give the server `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`. The key must never reach the website.
4. From `backend/`, start the server with `python scripts/run_server.py` (it asks for the settings),
   then in a second terminal run `python scripts/check_supabase.py`.

## Set up Gemini
Create an API key in Google AI Studio. `scripts/run_server.py` asks for it and lists the models it
can use. Check with a fictional prescription: `python scripts/check_gemini.py`. Extraction can take
up to about 90 seconds, so the website must wait at least that long for this one request.

## Review and approval
Check saving and approval with `python scripts/check_review.py`. The Tamil sentences in
`backend/app/scripts_ta.py` are **not yet reviewed**: run `python scripts/tamil_review.py` and give
`tamil-review.md` to a Tamil speaker before any audio is approved.

## Audio
`scripts/run_server.py` asks for an ElevenLabs key and lists the Tamil-capable models and your
voices. `python scripts/check_audio.py` records, approves and saves samples to `audio-samples/`.
After the wording is reviewed, `python scripts/make_clips.py` records the seven fixed clips into
`frontend/public/clips/`. Both use ElevenLabs credit.

## Publishing
`python scripts/check_publish.py` publishes a plan, opens the patient view, edits the plan and
archives it. It records one sentence, which uses a little ElevenLabs credit.

## Show Me
`python scripts/check_showme.py` builds and publishes a plan with two medicines, then runs both
questions with wrong answers, a retry and a help request. It records two sentences, which uses a
little ElevenLabs credit.

## Final checks
Run these when everything is set up; each says `PASS` or `FAIL` and stops at the first failure.
- `python scripts/check_privacy.py`: nothing in the database or storage can be read around the
  server, and files open only through the server's signed links (real project; needs the server).
- `python scripts/evaluate_extraction.py --model <name>`: reads 24 fictional prescriptions and writes
  `evaluation-results.md` (accuracy, missing information, flags, timing). Add `--audio` to time
  recording and `--showme` to include Show Me results. Uses Gemini quota; takes a few minutes.
- `python scripts/check_deployed.py <server address> <website address>`: after deploying, from every
  laptop used at judging. Uses no credit.

## AI tools
Gemini reads the prescription and ElevenLabs speaks the reviewed sentences; both run inside the
product. **Adaption is not used.** If the event requires a third live tool, this is not met yet.

## Deploy the server (Render, web service)
Leave the root directory empty, so the server can read `fixtures/`.

- Build: `pip install -r backend/requirements.txt`
- Start: `uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT`
- Environment: `PYTHON_VERSION=3.13.7`, `ALLOWED_ORIGINS=<website address>,http://localhost:5173`, `SUPABASE_URL`,
  `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`,
  `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL_ID`. Do not set `APP_MODE`.
