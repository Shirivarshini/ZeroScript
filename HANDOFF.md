# ZeroScript handoff

## Goal and source material

Build the frontend in stages from the supplied `ZeroScript-F-handoff.zip`. The user explicitly said to distinguish instructions in attached documents from their own request. Treat the archive as product and implementation reference material. The source brief is `PRD.md`; the design changes and F1–F7 task list are under `docs/superpowers/`.

## Decisions and completed work

- Created a standalone project in this directory because the archive contained documents, API contract, and fixtures, but no source code or Git repository.
- **F1 local work:** Vite/React/TypeScript scaffold, Tailwind, planned routes, Vercel SPA rewrite, generated OpenAPI types, typed API client, fixture mode, and a dashboard/plan overview. Fixture mode is used when `VITE_API_BASE_URL` is absent.
- **F2:** synthetic prescription, two distinct medicine packages, and a decoy in `fixtures/assets/`, copied to `frontend/public/`.
- **F3:** Supabase email/password sign-in and access gate; plan creation; source preview/upload/extraction; manual medicine entry; editable fields, package photo upload and identity checkbox; explicit sticky-flag resolution; `expected_revision` saves and reload on 409. Fixture mode is tested; live auth/API is not yet available.
- **F4:** professional approval on the current revision; one audio asset per instruction with script/provider/status/revision display; generation, playback, and approval; publication blocking reasons, in-person duration reminder, and patient-view link after publication. Unsaved review edits block these actions. Fixture audio uses short tones, and mock publication preserves a version snapshot while later draft edits occur.
- **F5:** patient plan uses published snapshots, package photos and dose, time and meal symbols. Instructions are sorted by time. A single audio element plays the introduction and instructions in sequence or replays one instruction. The screen has no written interface labels and includes accessible names and symbol-based error recovery.
- **F6:** Show Me presents picture choices and spoken prompts, replays the instruction after a wrong answer, rearranges choices for retry, and requests pharmacist help after a second wrong answer. Results show attempts, first-answer correctness, help and duration per session. Fixture sessions use the published snapshot and remain in memory.
- **F7 software work:** stronger control borders, playback indicators, forced-color styling and keyboard focus through Show Me. Added desktop and 320 px phone checks for control size, contrast, focus and overflow. The human check protocol is in `docs/F7-usability-check.md`.
- Applied the `frontend-design` skill to the pharmacist dashboard and plan overview. The generated `frontend-preview.png` is a mockup. `test-screenshots/` contains actual Playwright browser captures.
- Added Playwright desktop and phone tests. Fixed the unknown-plan lookup so an API error renders in the page instead of crashing React. Hid decorative hero art at phone width after screenshot review.
- Tightened fixture-mode approval so audio generation requires a verified plan and publication requires matching approved audio. Reset the prescription file picker after extraction.

## Verification (last run)

- `npm.cmd run build` — passed; includes TypeScript checking.
- `npm.cmd run lint` — passed.
- `npm.cmd run test:e2e -- --workers=1` — 36/36 passed across desktop and emulated phone, including F7 target size, play-button contrast, narrow layout, forced colors and keyboard focus. Browser checks found no console or failed-request errors in the main flows. Playwright stopped its test server. Node reported a `NO_COLOR` / `FORCE_COLOR` warning.
- Source, scripts, and tests credential-pattern scan — no matches. Environment files were not opened.
- The final webapp-testing and verify runs passed. `git diff --check` passed with line-ending warnings.
- The `frontend` branch was pushed through F6 at `80d6878`. F7 changes remain local and uncommitted.

## Pending and known gaps

1. **F7 human validation remains open.** Run `docs/F7-usability-check.md` with an unfamiliar participant on the presentation device and a phone. Browser emulation does not establish real-device usability or symbol comprehension.
2. **F1 live gate:** no server URL or deployment access was supplied. No deployment was performed.
3. Reviewed Tamil clips and spoken instruction audio are absent. Fixture MP3s are preview tones only. Live playback expects `intro.mp3`, the four question clips, `try_again.mp3` and `ask_pharmacist.mp3` in `frontend/public/clips/`.
4. Live Supabase/backend integration and pharmacist review of Tamil meaning and visual cues are unverified.

## Key paths

- `frontend/src/App.tsx` — current screens and routes.
- `frontend/src/index.css` — visual system and responsive styles.
- `frontend/src/api/client.ts` — live/fixture API functions.
- `frontend/src/api/auth.ts`, `frontend/src/PlanEditor.tsx`, `frontend/src/f3.css` — F3 sign-in and review UI.
- `frontend/src/AudioPublish.tsx`, `frontend/src/f4.css`, `frontend/scripts/make-fixture-audio.cjs` — F4 workflow and fixture audio.
- `frontend/src/PatientPlan.tsx`, `frontend/src/PatientSymbols.tsx`, `frontend/src/patient.css` — F5 patient plan and symbols.
- `frontend/src/ShowMe.tsx`, `frontend/src/CheckResults.tsx`, `frontend/src/api/mockChecks.ts` — F6 check flow, results and fixture sessions.
- `frontend/tests/f7.spec.ts`, `docs/F7-usability-check.md` — automated accessibility checks and the pending human session protocol.
- `frontend/src/types/api.ts` — generated from `contracts/openapi.json`; regenerate instead of editing by hand.
- `frontend/tests/app.spec.ts`, `frontend/tests/f3.spec.ts` through `f7.spec.ts`, `frontend/playwright.config.ts` — browser tests.
- `test-screenshots/` — actual desktop and phone captures of the dashboard, review, published plan, patient plan, Show Me and results.

Fixture plans and published snapshots live in memory. Use the review and publish flow before opening the patient view. Refreshing the browser resets fixture changes.

For local work on Windows: `cd frontend; npm.cmd install; npm.cmd run dev`. The frontend is useful for reviewing the F1–F7 prototype. Live audio and clinical use remain unverified.
