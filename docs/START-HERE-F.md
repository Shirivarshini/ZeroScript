# Start here: screens owner (F)

You build every screen in `frontend/`. The server is built separately by S. You can start now on
sample data; you do not need to wait for the server.

## Read, in this order
1. `PRD.md`: what the product must do. Ignore its 4-person ownership and schedule (sections 18, 21).
2. `docs/superpowers/specs/2026-12-14-zeroscript-design.md`: changes to the PRD.
3. `docs/superpowers/plans/2026-12-14-zeroscript-plan.md`: your tasks are **F1 to F7**.

Where they disagree: design doc and plan win over the PRD.

## Data format and sample data
| File | Use |
|---|---|
| `contracts/openapi.json` | Generate your types from this. Never hand-write API types. |
| `fixtures/plans.json` | `GET /api/plans` |
| `fixtures/plan_response.json` | Response of the plan routes (`PlanResponse`) |
| `fixtures/patient_view.json` | `GET /api/plans/{id}/patient` |
| `fixtures/check.json` | `session`: start a check. `answers`: the three possible answer results |
| `fixtures/results.json` | `GET /api/plans/{id}/checks` |
| `fixtures/plan_draft.json` | The draft from PRD section 13 |

Sample data points at files you make in F2: `/mock/prescription.png`, `/mock/package-a.png`,
`/mock/package-b.png` and `/decoy-package.png`, all under `frontend/public/`. It also names audio
files (`/mock/audio-a.mp3`, `/mock/audio-b.mp3`, `/clips/*.mp3`) that do not exist yet. Use any short
MP3 as a placeholder, and show the error symbol if one is missing.

## Set up (PowerShell, from the unzipped folder)
```powershell
npm.cmd create vite@latest frontend -- --template react-ts
```
```powershell
cd frontend; npm.cmd install; npm.cmd install react-router-dom @supabase/supabase-js lucide-react tailwindcss @tailwindcss/vite
```
```powershell
New-Item -ItemType Directory -Force src/types; npx.cmd openapi-typescript ../contracts/openapi.json -o src/types/api.ts
```
Put `VITE_USE_MOCK=true` in `frontend/.env.local`. Never commit that file.

## Paste this to ChatGPT or Codex, once per task
> Read PRD.md, docs/superpowers/specs/2026-12-14-zeroscript-design.md and
> docs/superpowers/plans/2026-12-14-zeroscript-plan.md. Do task F1 only. Stay inside frontend/ and
> fixtures/assets/. Use the generated types in src/types/api.ts and never hand-write API types. Use
> the JSON in fixtures/ for mock mode. Run `npm.cmd run build` and report changed files and anything
> unresolved.

Change `F1` for each next task. Codex: open the unzipped folder. Chat only: upload the zip.

## Ask S for
| What | Needed by |
|---|---|
| GitHub repo invite (then move your `frontend/` into it) | hour 0.5 |
| `VITE_API_BASE_URL` (Render address) | hour 1 |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` | hour 1.5 |
| Pharmacist sign-in (send privately, not in the repo) | hour 1.5 |
| The seven Tamil clips | hour 3.5 |

You never need the server's secret keys. If one reaches you, tell S so it can be replaced.

If the data format seems wrong or a field is missing, ask S to change it, then regenerate your types.

## How the server behaves (changes since the first version of this note)
- **Types:** `contracts/openapi.json` was rebuilt. `PlanResponse` and `PlanSummary` have a new
  `archived` field, `PatchPlan` allows at most 3 medicines, and errors can be `INTERNAL_ERROR` (500).
  Regenerate `src/types/api.ts`.
- **Waiting:** reading a prescription (`/extract`) can take about 90 seconds, so wait at least 100 s
  for that request only. Ask before running it again: it replaces the medicines and their photos.
- **Saving:** send new medicines and instructions with `id: ""`. The server keeps `package_photo_id`
  and `source_text`, writes the Tamil sentences, and clears the identity tick when a medicine is
  renamed. Every save removes approval, so save only when something changed.
- **Order of steps:** upload, read, edit, add photos and tick identities, approve (`/verify`),
  record and approve each sentence (`/audio`, `/audio/{id}/approve`), publish, open the patient view.
  `PlanResponse.status` tells you where a plan is: `draft`, `review_required`, `verified`,
  `audio_pending`, `ready_to_publish`, `published`.
- **Patient view:** `GET /api/plans/{id}/patient` returns the newest published version, with fresh
  links for the photos and recordings. It is 404 before publishing and after archiving.
- **Show Me** (`/checks`): start a session after publishing. Each question has `prompt_clip` (play
  `/clips/<name>.mp3`), optional `shown_image_url`, and `choices` (a package picture or a time of day).
  Send each tap to `/api/checks/{session_id}/answers`. `retry`: play `try_again`, then
  `replay_audio_url`, and show the rearranged `choices`. `help`: play the replay, then
  `ask_pharmacist`, and mark the question as needing the pharmacist. Ignore extra taps on a closed
  question (422). After a newer version is published an old session gets 409 `STALE_VERSION`:
  start a new one. Results (`GET /checks`): `attempts` of 0 means not answered.
- **After any edit** every recording needs approving again, including unchanged ones. Ask for each
  recording again (unchanged ones are free), then approve each, then publish.
