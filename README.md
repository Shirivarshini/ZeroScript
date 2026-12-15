# ZeroScript implementation

This directory contains the supplied handoff documents and the frontend work begun from its F1–F7 plan. The prescription and package artwork is synthetic demonstration data.

## Progress

- **F1:** React/TypeScript/Vite app, requested routes, Tailwind setup, generated OpenAPI types, typed API client, fixture mode, and Vercel SPA rewrite. The dashboard and plan overview load the fixture.
- **F2:** fictional prescription, two distinct medicine packages, and decoy PNGs in `fixtures/assets/` and `frontend/public/`.
- **F3:** Supabase email/password sign-in, plan creation, prescription preview/upload/extraction, manual entry, editable review fields, package uploads and identity confirmation, field-specific blocking issues, explicit sticky-flag resolution, and stale-revision reload. The fixture flow has been tested; live Supabase and server integration still need credentials and a server URL.
- **F4:** professional plan approval, per-instruction recording generation, full-playback preview before audio approval, publish checks with blocking reasons, an in-person duration reminder, and a patient-view link after publication. Fixture recordings are short preview tones, not spoken instructions; mock publication simulates the workflow only.
- **F5:** text-free patient plan with verified package photos, dose, time and meal symbols, ordered instructions, audio playback and replay, and a return control. The live introduction expects `frontend/public/clips/intro.mp3`, which still needs a reviewed Tamil recording.
- **F6:** Show Me uses spoken prompts, picture choices, replay and retry feedback, and a pharmacist-help screen. Results show first-answer correctness, attempts, help and duration per session. Fixture sessions are held in memory. The live flow needs reviewed clips in `frontend/public/clips/`.
- **F7:** stronger control borders, playback cues, keyboard focus through Show Me, and checks at desktop and 320 px phone widths. The symbol comprehension and real-device checks are described in `docs/F7-usability-check.md` and still need a participant and presentation device.

## Run locally

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Without `VITE_API_BASE_URL`, the client uses the included fixtures. Configure `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY` in your local environment to connect the API and Supabase. Keep local environment files private. Run `npm.cmd run build`, `npm.cmd run lint`, and `npm.cmd run test:e2e` to verify the current frontend. The Playwright suite checks desktop and phone layouts, review, publication, patient playback, and browser errors. Captured screenshots are in `test-screenshots/`. Run `npm.cmd run fixtures:audio` if the fixture audio files need regeneration.

The live deployment gate from F1 requires a server URL and deployment access that were not included in the archive. No deployment has been performed.
