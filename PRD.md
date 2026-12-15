# ZeroScript — Updated Product Requirements Document

**Team:** Synapse  
**Event:** Unscripted 2026  
**Track:** 02 — Care for Patients Who Can’t Read  
**Team size:** 4  
**Build window:** 8 hours  
**Version:** 2.0 — Integrated Hackathon MVP  
**Primary deliverable:** A deployed prescription-to-verified-visual-and-voice workflow with a comprehension check.

## 1. Product overview

### 1.1 Product vision

ZeroScript is an AI-assisted medication accessibility platform that transforms a prescription into a verified, text-free visual medication plan with spoken guidance.

It is designed for patients who cannot read, have limited health literacy, or struggle to understand conventional prescription instructions.

ZeroScript communicates reviewed instructions through:

- Verified medication or packaging photographs.
- Consistent visual identifiers.
- Dose illustrations.
- Confirmed time-of-day and food-related symbols.
- Spoken instructions in a supported language.
- Simple visual comprehension interactions.

### 1.2 Product purpose

ZeroScript communicates an existing prescription after pharmacist or clinician verification.

The application preserves prescribed instructions and flags uncertainty for human clarification.

### 1.3 Target users

| User | Need |
|---|---|
| Patient | Understand medication instructions through pictures and speech |
| Caregiver | Assist with upload, navigation, and replay |
| Pharmacist or clinician | Review extracted instructions, clarify uncertainty, and approve the plan |

### 1.4 Core user story

> As a pharmacist, I can review a prescription, correct extraction errors, approve a visual and spoken medication plan, and check whether the patient can interpret its instructions.

### 1.5 Hackathon success

A judge can watch a prescription become a reviewed patient plan, hear the matching audio, and complete a picture-based question that records a misunderstanding and provides support.

## 2. Decisions and assumptions

| Item | Decision |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI, Pydantic |
| Database and storage | Supabase |
| Primary extraction | Gemini image input, after verifying selected-model support |
| Model experiment | Adaption |
| Voice | ElevenLabs |
| Patient handoff | Same authenticated device |
| MVP language | Tamil, reviewed by a competent Tamil speaker |
| Professional interface | English |
| Demo data | Fictional prescriptions and fictional medication packages |
| Plan size | Up to three medicines |
| First deployment | Within the first hour |
| Feature freeze | End of hour six |

Confirm the event name and track before submission. This document uses the information visible in the supplied slides.

API availability, quotas, credits, and training requirements must be checked in the actual accounts.

## 3. Problem statement

Patients may leave a medical consultation with prescriptions they cannot read or understand. Written instructions, unfamiliar abbreviations, multiple medicines, and complex schedules can create a communication gap.

Potential consequences include:

- Confusing one medicine with another.
- Misunderstanding dose or frequency.
- Taking medicine at an unintended time.
- Missing prescribed doses.
- Depending on another person to interpret instructions.

### Core problem

> How can patients with limited literacy understand verified medication instructions without reading a conventional prescription?

## 4. Product differentiation

The demonstration combines three capabilities.

### 4.1 Visual communication

The patient plan uses verified package photographs, dose illustrations, and reviewed time and meal cues.

Each displayed medicine must connect to the corresponding physical package.

### 4.2 Show Me comprehension support

The patient hears a question and selects a matching picture.

The application records the answer, replays the relevant instruction after an incorrect selection, and asks the pharmacist to help when confusion continues.

### 4.3 Matching audio and visual highlights

The application highlights the corresponding instruction card while its audio plays.

For the MVP, highlighting the whole relevant card is sufficient. Precise word-by-word animation is a later enhancement.

These are product design goals. Clinical effectiveness requires separate evaluation.

## 5. MVP scope and priorities

### 5.1 Required features — P0

| Feature | Required behavior |
|---|---|
| Prescription upload | Accept a JPG or PNG prescription image |
| Extraction | Gemini returns a structured draft with source text and review issues |
| Validation | Backend checks response structure and supported values |
| Manual entry | Pharmacist can create or complete a draft when extraction fails |
| Professional review | Pharmacist compares fields with the original prescription |
| Medication identity | Each medicine has a verified package photograph |
| Visual plan | Approved instructions map to consistent patient-facing cues |
| Voice generation | ElevenLabs generates audio from reviewed Tamil scripts |
| Audio storage | Store and reuse audio for the exact approved instructions |
| Audio preview | Pharmacist reviews the recordings before publication |
| Patient view | Display the active published plan through a text-free interface |
| Show Me | Run two picture-based questions and record attempts |
| Version consistency | Changes require renewed review and matching audio approval |
| Shared deployment | All teammates can test the same deployed application |

### 5.2 Optional enhancements — P1

Add these only after the full P0 journey works:

- Audio-speed control.
- Adjustable visual size.
- Additional tested language.
- More detailed audio-to-symbol highlighting.
- An existing local OCR component, if image extraction proves insufficient.
- Adaption live inference, if a working deployment is available.

### 5.3 Future scope

- PDF input.
- Patient QR links and independent patient sessions.
- Multiple caregiver accounts.
- Reminder notifications.
- Dose-completion reporting.
- Adherence dashboards.
- Offline access and synchronization.
- Automated medication-interaction checks.
- Packaging recognition.
- Clinical-system integrations.
- Complex medication schedules.

Dose tracking and reminders are excluded from the MVP workflow.

## 6. Supported medication instructions

The initial demonstration supports scheduled oral tablets or capsules whose instructions can be represented clearly.

Use fictional examples with:

- One or two whole units per administration.
- Explicitly reviewed time periods.
- Clearly reviewed meal instructions when present.
- Up to three medicines in one plan.

Instructions requiring additional interpretation remain flagged for pharmacist handling.

Examples include:

- Tapering schedules.
- Variable doses.
- “As needed” instructions.
- Unclear names or handwriting.
- Instructions outside the supported visual vocabulary.

### Timing and meal rules

- Preserve the original prescription wording.
- A frequency such as “twice daily” requires pharmacist confirmation before assignment to morning and night.
- Missing meal instructions remain unspecified.
- Display food or water cues only when they belong to the verified instructions.
- Display duration only when confirmed and representable in the supported interface.

A failed extraction must not silently supply missing clinical details.

## 7. Roles and approval permissions

| Role | Allowed actions |
|---|---|
| Caregiver | Assist with upload, provide a package photograph, help navigate, replay instructions |
| Pharmacist or clinician | Correct clinical fields, resolve ambiguity, confirm medicine identity, approve scripts and recordings, publish |
| Patient | View the published plan, play audio, complete comprehension questions |

For the hackathon:

- Use one seeded authenticated pharmacist account.
- Use the same device for the patient handoff.
- Keep a clear return control for the professional interface.
- Describe role-playing and fictional data accurately during judging.

A caregiver’s assistance does not resolve ambiguous medication instructions. Those require pharmacist or clinician clarification.

## 8. End-to-end workflow

### Stage 1 — Create draft

1. Pharmacist signs in.
2. Creates a plan with a reference code.
3. Selects the patient’s supported language.
4. Uploads the fictional prescription.

### Stage 2 — Extract

1. Backend checks file type and size.
2. Gemini reads the prescription image.
3. Backend validates the structured response.
4. The interface displays legible extracted fields.
5. Missing or uncertain fields appear as review issues.

If extraction fails, the pharmacist can enter the instructions manually.

### Stage 3 — Review

1. Show the original image beside the extracted fields.
2. Pharmacist corrects errors.
3. Pharmacist confirms timing and meal instructions.
4. Add and verify each package photograph.
5. Resolve every blocking issue.
6. Approve the structured plan and patient-facing scripts.

### Stage 4 — Generate audio

1. Generate audio from the reviewed Tamil scripts.
2. Store recordings against the current draft revision and script hash.
3. Pharmacist previews every required recording.
4. Record audio approval.

### Stage 5 — Publish

1. Backend validates the current draft revision.
2. Confirm professional approval and audio approval match that revision.
3. Create an immutable published snapshot.
4. Mark it as the active patient version.

### Stage 6 — Patient handoff

1. Pharmacist opens patient mode on the same device.
2. Patient taps a large play control to enable audio.
3. The relevant instruction card highlights during playback.
4. Patient can replay any instruction.

### Stage 7 — Show Me

1. Present a spoken question.
2. Show large picture choices.
3. Record the selected choice.
4. Replay the relevant instruction after an incorrect answer.
5. Rearrange the choices for the retry.
6. After a second incorrect answer, request pharmacist explanation.

## 9. Screens and accessibility

| Screen | Required content |
|---|---|
| Dashboard | Create plan, reference code, status, open plan |
| Upload | Image picker, preview, processing state, manual-entry option |
| Review | Original prescription, editable fields, review issues, package photographs |
| Audio review | Reviewed script, generation state, play control, approval |
| Publish | Validation result and open-patient-view action |
| Patient plan | Package photographs, dose illustrations, time/meal cues, audio controls |
| Show Me | Spoken prompt and picture choices |
| Results | First-attempt answers, retries, explanation requests |

### Patient interface requirements

- Zero written labels or instructions in the normal patient plan.
- Dose quantities represented with tablet or capsule illustrations.
- Large controls, at least 48 × 48 pixels.
- High contrast and consistent placement.
- Color paired with shape or imagery.
- Accessible names for screen readers.
- One recording playing at a time.
- Replay available for every instruction.
- A spoken introduction to unfamiliar visual cues.
- Visible loading and playback feedback through consistent symbols.

### Medication identity

Each medicine needs a pharmacist-verified package photograph.

For fictional demo packages, use visibly distinct packages with matching physical identifiers, such as different shapes.

Use the same verified photograph in:

- The review screen.
- The patient plan.
- Audio playback highlighting.
- Comprehension questions.

### Initial visual vocabulary

| Meaning | Candidate representation |
|---|---|
| Morning | Sunrise |
| Afternoon | Sun |
| Night | Moon |
| Before food | Reviewed before-meal sequence |
| With food | Medicine and meal shown together |
| After food | Reviewed after-meal sequence |
| One unit | One tablet or capsule illustration |
| Two units | Two tablet or capsule illustrations |
| Replay | Speaker/play control |
| Needs assistance | Consistent help symbol |

Validate these cues with someone unfamiliar with the interface. Empty and full plates can be interpreted differently, so the chosen meal cues need a spoken explanation and usability check.

## 10. Show Me behavior and measurement

The MVP includes two questions:

1. Identify the correct medication package.
2. Identify a timing or meal cue for a reviewed instruction.

### Question behavior

- Questions reference stable medication and instruction IDs.
- Every question belongs to a published plan version.
- Incorrect answers trigger a relevant replay.
- The second attempt uses rearranged choices.
- A second incorrect answer produces a pharmacist-help result.
- A replacement published plan starts a new comprehension session.

### Recorded measures

- First-attempt correctness.
- Number of attempts.
- Instructions needing explanation.
- Session completion time.

These measure performance on the interaction. They do not establish ingestion, adherence, or clinical effectiveness.

## 11. Technology stack

| Layer | Technology | MVP decision |
|---|---|---|
| Frontend | React + TypeScript + Vite | One responsive web application |
| Styling | Tailwind CSS | Consistent reusable components |
| Icons | One icon library and reviewed visual assets | Consistent symbols |
| Backend | Python + FastAPI | One API service |
| Validation | Pydantic | Authoritative server schemas |
| Image checks | Pillow, if needed | Lightweight validation |
| Extraction | Gemini API | Direct image extraction after access test |
| Adaptation | Adaption | Controlled development/evaluation experiment |
| Voice | ElevenLabs | Reviewed scripts and stored audio |
| Authentication | Supabase Auth | One seeded professional account |
| Database | Supabase Postgres | Drafts, published versions, assets, results |
| Storage | Private Supabase Storage | Prescription images, package photos, audio |
| Frontend hosting | Vercel | Deploy from GitHub |
| Backend hosting | One FastAPI-compatible host | Choose and test in the first hour |

A separate local OCR installation, animation framework, message queue, and additional microservices are optional additions.

Use bounded synchronous operations for the initial extraction and per-instruction audio requests. Test them against the actual backend host’s execution limits. If they exceed those limits, use that host’s supported job mechanism.

## 12. AI implementation

### 12.1 Gemini — prescription extraction

Input:

- Fictional prescription image.
- Required response schema.
- Instructions to preserve source text and flag uncertainty.

Output:

- Medicine entries.
- Original instruction text.
- Extracted dose and frequency.
- Proposed timing and meal fields where explicit.
- Review issues for uncertain or missing information.

Implementation requirements:

- Call from FastAPI.
- Configure the model through an environment variable.
- Validate structure and value ranges with Pydantic.
- Permit incomplete clinical fields inside a review-required draft.
- Reject malformed response structures.
- Preserve the source image and extracted wording.
- Use request timeouts and limited retries for transient errors.
- Handle quota failures through manual entry.
- Reuse a successful extraction for the same source and configuration.

A structurally valid draft can contain unresolved fields. Publication requires those fields to be resolved.

### 12.2 Adaption — controlled model experiment

Purpose:

Evaluate whether a supported adapted model can convert prescription text into the shared draft schema.

Process:

1. Confirm account access, supported workflows, costs, and dataset requirements.
2. Prepare synthetic examples with expected outputs.
3. Separate training and evaluation examples before training.
4. Establish a baseline on the evaluation set.
5. Run one controlled experiment if feasible.
6. Compare valid-schema rate, field correctness, and handling of missing information.
7. Record dataset size, model configuration, results, and limitations.
8. Integrate inference only if a compatible deployment is tested in time.

Credit allowances remain unverified. Record actual per-account credits and transfer restrictions before spending.

### Three-tool compliance decision

Confirm whether the event accepts development-time model adaptation or requires three live product integrations.

- If an evaluated adaptation experiment qualifies, retain it alongside the working Gemini and ElevenLabs flow.
- If all three must run inside the product, test Adaption inference access immediately and treat that integration as a delivery dependency.
- If the required access cannot be obtained, report the unmet dependency accurately.

An experiment must not be presented as a live inference integration.

### 12.3 ElevenLabs — reviewed voice guidance

Process:

1. Read the approved structured instruction.
2. Select a controlled Tamil template.
3. Review the complete Tamil script.
4. Generate audio.
5. Store it with the exact script hash and draft revision.
6. Preview the recording.
7. Approve it for publication.

Use one short recording per instruction card. Highlight that card during playback.

Check actual language support, voice availability, credits, and API access in the account.

### Voice fallback

- Previously generated recordings remain reusable while their instructions remain valid.
- Browser speech can be an optional fallback after the exact Tamil voice is tested.
- Clearly identify fallback providers in the professional interface and demonstration.
- A failed request preserves the draft and approved visual preview.
- Existing published plans remain accessible without regenerating their audio.
- A new complete visual-and-audio publication requires its matching audio approvals.

The normal judging flow must demonstrate ElevenLabs successfully.

## 13. Shared data contract

Use snake_case JSON field names across the API, fixtures, and frontend.

Pydantic models are authoritative. Commit the exported OpenAPI document and matching frontend types.

### Draft fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Stable plan ID |
| `reference_code` | string | Short professional reference |
| `draft_revision` | integer | Increases when editable content changes |
| `status` | enum | Current preparation state |
| `language` | string | Reviewed audio language |
| `timezone` | string | Explicit plan timezone |
| `source_file_id` | string or null | Private prescription asset |
| `medications` | array | Up to three medication records |
| `review_issues` | array | Blocking or informational findings |

### Medication fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Stable medication ID |
| `source_text` | string | Original extracted wording |
| `medicine_name` | string or null | Professional-facing name |
| `package_photo_id` | string or null | Private package photograph |
| `identity_verified` | boolean | Professional confirmation |
| `duration_text` | string or null | Confirmed duration |
| `instructions` | array | Supported administration instructions |
| `review_issues` | array | Medication-specific findings |

### Instruction fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Stable instruction ID |
| `quantity` | integer or null | Confirmed units per administration |
| `unit` | enum or null | `tablet` or `capsule` |
| `time_period` | enum or null | `morning`, `afternoon`, or `night` |
| `meal_relation` | enum | `before_food`, `with_food`, `after_food`, `unspecified`, or `needs_review` |
| `spoken_script` | string or null | Reviewed language-specific script |
| `review_issues` | array | Instruction-specific findings |

### General rules

- Null means unresolved or absent as defined by the field.
- `unspecified` preserves the absence of meal instructions.
- `needs_review` indicates unresolved interpretation.
- Medicine and instruction IDs stay stable when display order changes.
- UI labels can differ from API names, but network payloads follow the contract.
- Correct-answer metadata stays on the server.

### Shared fixture

Commit this shape as `fixtures/plan_draft.json`.

```json
{
  "id": "demo-plan-001",
  "reference_code": "DEMO-001",
  "draft_revision": 1,
  "status": "review_required",
  "language": "ta",
  "timezone": "Asia/Kolkata",
  "source_file_id": "fixture-prescription",
  "medications": [
    {
      "id": "demo-med-a",
      "source_text": "FICTIONAL MEDICINE A: one tablet in the morning after food.",
      "medicine_name": "FICTIONAL MEDICINE A",
      "package_photo_id": "fixture-package-a",
      "identity_verified": false,
      "duration_text": null,
      "instructions": [
        {
          "id": "demo-instruction-a",
          "quantity": 1,
          "unit": "tablet",
          "time_period": "morning",
          "meal_relation": "after_food",
          "spoken_script": null,
          "review_issues": ["SCRIPT_REVIEW_REQUIRED"]
        }
      ],
      "review_issues": ["IDENTITY_REVIEW_REQUIRED"]
    },
    {
      "id": "demo-med-b",
      "source_text": "FICTIONAL MEDICINE B: one capsule at night.",
      "medicine_name": "FICTIONAL MEDICINE B",
      "package_photo_id": "fixture-package-b",
      "identity_verified": false,
      "duration_text": null,
      "instructions": [
        {
          "id": "demo-instruction-b",
          "quantity": 1,
          "unit": "capsule",
          "time_period": "night",
          "meal_relation": "unspecified",
          "spoken_script": null,
          "review_issues": ["SCRIPT_REVIEW_REQUIRED"]
        }
      ],
      "review_issues": ["IDENTITY_REVIEW_REQUIRED"]
    }
  ],
  "review_issues": ["PROFESSIONAL_REVIEW_REQUIRED"]
}
```

This fixture is fictional development data. It begins unapproved and goes through the review flow.

Provide the corresponding prescription image and two distinct fictional package photographs in the fixture assets.

## 14. API contract

Prefix routes with `/api`.

Professional routes require the authenticated account and server-side ownership checks.

| Method and route | Purpose |
|---|---|
| `GET /health` | Confirm backend readiness |
| `POST /api/plans` | Create a draft |
| `GET /api/plans/{plan_id}` | Retrieve professional draft and publication status |
| `POST /api/plans/{plan_id}/source` | Upload prescription image |
| `POST /api/plans/{plan_id}/package-photo` | Upload a medication package photograph |
| `POST /api/plans/{plan_id}/extract` | Run extraction into the current draft |
| `PATCH /api/plans/{plan_id}` | Save reviewed fields |
| `POST /api/plans/{plan_id}/verify` | Approve structured fields and scripts |
| `POST /api/plans/{plan_id}/audio` | Generate audio for one instruction |
| `POST /api/audio/{audio_id}/approve` | Approve a matching recording |
| `POST /api/plans/{plan_id}/publish` | Create the active immutable snapshot |
| `GET /api/plans/{plan_id}/patient` | Return the active patient-view data |
| `POST /api/plans/{plan_id}/checks` | Start a comprehension session |
| `POST /api/checks/{session_id}/answers` | Record and evaluate an answer |
| `POST /api/plans/{plan_id}/archive` | Disable patient access to the plan |

### Request rules

- Editable operations include `expected_revision`.
- Generation and publication requests include an `Idempotency-Key`.
- Bind idempotency records to the account, operation, and request payload.
- Reject reuse of a key with a different payload.
- Return `409` for stale revisions.
- File uploads use multipart requests.
- JSON responses use the shared contract.
- The backend enforces approval requirements.

### Upload limits

For the MVP:

- JPG or PNG.
- Maximum 5 MB per image.
- Validate the actual file contents.
- Store originals in private storage.

These limits are implementation choices and can be adjusted before the contract is frozen.

### Error format

```json
{
  "error": {
    "code": "REVIEW_REQUIRED",
    "message": "Resolve the flagged instruction before publishing.",
    "field_ids": [
      "demo-med-a.instructions.demo-instruction-a.quantity"
    ],
    "retryable": false
  }
}
```

### Response conventions

| Status | Use |
|---|---|
| `200` | Successful read or operation |
| `201` | Created resource |
| `401` | Authentication required |
| `403` | Access denied |
| `409` | Stale revision or conflicting operation |
| `413` | Image exceeds size limit |
| `422` | Invalid input or unresolved publication requirements |
| `429` | Rate limit |
| `503` | Required service temporarily unavailable |

The frontend must stop its loading state and display a recoverable message after an error or timeout.

## 15. Plan state and audio-version rules

### Preparation states

```text
draft
  -> review_required
  -> verified
  -> audio_pending
  -> ready_to_publish
  -> published
```

Archiving disables the patient view.

### Draft revisions

- Every editable content change increments `draft_revision`.
- Save only if `expected_revision` matches.
- A content change clears professional approval for the draft.
- Changes affecting a script require new matching audio approval.
- An extraction response for an outdated revision cannot overwrite newer edits.

### Audio identity

Each recording stores:

- Plan ID.
- Draft revision.
- Instruction ID.
- Language.
- Exact script hash.
- Voice configuration.
- Provider.
- Generation status.
- Approval status and reviewer.
- Private storage path.

A recording is eligible for publication only when its script, language, voice configuration, instruction association, and review match the current draft.

Identical stored audio may be reused when its content hash matches, followed by approval against the current revision.

### Publication

Publishing must atomically:

1. Recheck the draft revision.
2. Validate all required fields.
3. Confirm medication identity.
4. Confirm professional approval.
5. Confirm matching audio approval.
6. Create a published snapshot.
7. Set the active version.

Retrying the same publish request returns the same result.

### Published versions

- A published snapshot is immutable.
- Editing prepares a new draft.
- Replacing the active version requires another successful publication.
- Patient views use the active snapshot.
- Comprehension sessions reference that snapshot.
- Submitting an answer for a superseded version returns a stale-version response.

### Generation retries

Reuse stored successful assets before making another provider request.

An interrupted provider request can have an uncertain billing outcome. Avoid uncontrolled retries and record operation status for diagnosis.

## 16. Minimum persistence model

| Entity | Required information |
|---|---|
| Professional account | Auth ID and trusted application role |
| Plans | Owner, reference, current draft, revision, status, active version |
| Published versions | Plan ID, version number, immutable patient payload, publication time |
| Assets | Owner, plan, type, private storage path |
| Audio assets | Instruction association, hashes, revision, provider, approval |
| Verification records | Plan revision, reviewer, approval time |
| Comprehension sessions | Published version, questions, attempts, results |
| Operation records | Idempotency key, payload hash, state, result reference |

Structured medication data may be stored in a validated JSONB draft and snapshot for the MVP.

Enforce account ownership in the API and database access rules. If using a privileged database key, perform ownership checks before every access.

## 17. Failure handling

| Failure | Required behavior |
|---|---|
| Blurry image | Preserve draft and request a clearer image or manual entry |
| Gemini quota exhausted | Offer manual entry and keep published plans available |
| Invalid extraction structure | Controlled retry, then a recoverable error |
| Missing medication field | Keep the draft in review |
| Unsupported schedule | Request pharmacist handling |
| Missing package photograph | Block publication |
| Adaption unavailable | Record the dependency and follow the event-compliance decision |
| ElevenLabs unavailable | Preserve approved data, existing assets, and visual preview |
| Wrong language or script | Correct, regenerate, and review |
| Audio playback fails | Preserve the visual plan and offer retry/help controls |
| Stale draft save | Reject with `409` and request reload |
| Old extraction arrives late | Reject its write to the newer draft |
| Duplicate publish | Return the existing publication result |
| Network interruption | Preserve saved state and allow a controlled retry |

A prepared fictional plan and backup recording can support judging. Identify prepared content when used.

## 18. Repository and team ownership

### Repository structure

```text
zeroscript/
├── frontend/
│   └── src/
│       ├── pharmacist/
│       ├── patient/
│       ├── components/
│       ├── api/
│       └── types/
├── backend/
│   └── app/
│       ├── routes/
│       ├── schemas/
│       ├── services/
│       └── database/
├── contracts/
│   ├── openapi.json
│   └── examples/
├── fixtures/
│   ├── plan_draft.json
│   └── assets/
├── supabase/
│   └── migrations/
├── PRD.md
├── README.md
└── .gitignore
```

### Ownership

| Member | Primary responsibility | Shared-file responsibility |
|---|---|---|
| 1 | Pharmacist frontend, frontend deployment, merge coordination | Frontend setup and dependency changes |
| 2 | FastAPI, database, authentication, publication rules, backend deployment | API contract and database migrations |
| 3 | Gemini extraction, manual fallback support, Adaption experiment | AI modules and extraction evaluation |
| 4 | Patient frontend, ElevenLabs integration, Show Me, accessibility | Patient assets and audio integration |

Member 4 owns patient screens from the beginning. Member 1 focuses on professional screens.

Member 4 coordinates backend voice changes with Member 2.

Member 2 exports contract updates. A contract change includes its affected frontend caller and fixture updates.

## 19. Git and integration workflow

### Initial setup

1. Create one GitHub repository.
2. Commit the frontend and backend skeletons.
3. Commit the API examples and fictional fixture.
4. Create a shared Supabase development project.
5. Deploy the skeleton.
6. Give every teammate the same setup instructions.

### Daily task loop

```text
Update main
    -> create task branch
    -> implement one behavior
    -> test locally
    -> push branch
    -> open pull request
    -> review
    -> merge
    -> verify deployed behavior
```

Use short task branches such as:

- `feat/pharmacist-review`
- `feat/gemini-extraction`
- `feat/patient-cards`
- `feat/audio-playback`

### Integration rules

- Merge a working frontend-to-backend path within the first hour.
- Use the same fictional fixture across both interfaces.
- Coordinate shared-file edits before starting them.
- Route database migrations through Member 2.
- Route dependency changes through the relevant project owner.
- Include callers when changing API fields.
- Resolve a broken shared flow before adding another feature.
- Keep real secrets out of commits and chat prompts.

### Pull-request checks

- Relevant build or validation checks pass.
- Changed behavior works through the application.
- Contract and fixtures match.
- Approval and audio-version behavior remains consistent.
- One teammate reviews changes touching shared contracts or publication rules.

## 20. Deployment and environment configuration

### Deployment structure

```text
Four local development environments
                |
                v
          GitHub repository
                |
              main
                |
       +--------+---------+
       |                  |
       v                  v
 Vercel frontend     FastAPI host
                          |
                          v
                 Supabase + AI services
```

### First-hour deployment

1. Backend exposes `/health`.
2. Backend serves a fictional plan through the agreed API.
3. Frontend loads and renders that plan.
4. Database saves and retrieves a draft.
5. Test the shared URL on at least two laptops.

### Environment variables

Frontend:

```env
VITE_API_BASE_URL=
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```

Backend:

```env
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
GEMINI_API_KEY=
GEMINI_MODEL=
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
ELEVENLABS_MODEL_ID=
ALLOWED_ORIGINS=
```

Add Adaption configuration only after confirming its documented integration.

Frontend environment values are visible to browser users. Store privileged credentials and provider keys in backend configuration.

Commit placeholder `.env.example` files. Ignore real `.env` files.

### Host configuration

- Frontend project root is `frontend/`.
- Backend project root is `backend/`.
- Both deploy from `main`.
- Backend listens on the port supplied by its host.
- Configure allowed frontend and local-development origins.
- Test timeouts and startup behavior before judging.
- Database migrations run once through the assigned owner.
- Preview frontends must clearly use an intended backend environment.

A preview deployment may share the development backend and database. Use distinct fictional plan IDs during testing.

### Shared deployment check

After each meaningful merge:

1. Open the deployed app.
2. Open or create the fictional plan.
3. Save one review change.
4. Confirm the active patient view.
5. Play one recording.
6. Answer one comprehension question.

## 21. Eight-hour development schedule

| Time | Member 1 | Member 2 | Member 3 | Member 4 |
|---|---|---|---|---|
| 0:00–0:30 | Frontend skeleton and review layout | API schema, database, auth setup | Test Gemini and Adaption access | Test ElevenLabs and prepare visual assets |
| 0:30–1:00 | Deploy frontend and render fixture | Deploy backend and save/load fixture | Build extraction request against contract | Render patient cards from fixture |
| 1:00–2:00 | Upload and editable review | Upload, validation, ownership checks | Gemini draft extraction and uncertainty handling | Package-photo cards and audio request |
| 2:00–3:00 | Professional confirmation and scripts | Verification and revision checks | Manual fallback and feasible Adaption experiment | Stored audio, playback, card highlighting |
| 3:00–4:00 | Audio review and publication screen | Atomic publication and active snapshot | Extraction evaluation and provider errors | Patient handoff and two Show Me questions |
| 4:00–5:00 | Complete professional journey | Audio-version and stale-request checks | Finish/document Adaption outcome | Results, replay, and help behavior |
| 5:00–6:00 | Integration fixes | Integration fixes | Failure checks | Accessibility and device checks |
| 6:00–7:00 | Rehearse demo and fix defects | Verify deployment and permissions | Verify AI evidence and fallback | Verify Tamil audio and comprehension flow |
| 7:00–8:00 | Final submission and backup | Final deployment verification | Record limitations and measured results | Backup video and final rehearsal |

### Hard gates

- By hour 1, the deployed frontend loads a backend fixture.
- By hour 2, upload and extraction produce an editable draft.
- By hour 4, a reviewed plan publishes with matching audio.
- By hour 5, Show Me works end to end.
- By hour 6, freeze features.
- Final two hours focus on defects, rehearsal, and submission.

If time slips, cut optional settings, extra languages, and visual polish. Preserve professional review, medication identity, matching audio, and the comprehension interaction.

## 22. Testing and acceptance criteria

### Functional checks

- Valid JPG/PNG upload works.
- Oversized or invalid files produce a useful error.
- Extracted fields are editable beside the original image.
- Ambiguous fields remain flagged.
- Manual entry reaches the same review flow.
- Medication photographs stay associated with the correct items.
- Tamil scripts and recordings match the approved instructions.
- Published patient view contains zero written instructions.
- Replay highlights the matching card.
- Show Me records correct answers and retries.

### Consistency checks

- Stale saves return a conflict.
- Late extraction cannot overwrite newer edits.
- Changed instructions require renewed approval.
- Outdated audio cannot be published.
- Duplicate publication produces one snapshot.
- Comprehension answers remain attached to their tested version.
- Reordering medicines preserves ID associations.

### Failure checks

- Gemini returns a quota error.
- Gemini times out.
- ElevenLabs fails during generation.
- Audio fails during playback.
- Network drops during saving.
- Another account requests a private plan.
- An archived plan is opened in patient mode.

### Automated regression priorities

Write focused checks for:

1. Publication approval gates.
2. Stale-audio rejection.
3. Draft-revision conflicts.
4. Duplicate publication.
5. Account ownership.
6. Question-to-medication mapping.

Check visual comprehension and Tamil audio meaning with people.

### MVP completion

The complete deployed journey works twice on the presentation device, including one incorrect answer and its recovery.

## 23. Evaluation and claims

Record:

- Number and type of fictional prescriptions tested.
- Field-level correctness against reviewed expected outputs.
- Valid-schema rate.
- Handling of deliberately missing information.
- Extraction and voice-generation latency.
- First-attempt comprehension answers.
- Retries and help requests.

State sample size and testing conditions.

Reach, cost reduction, and medication-error reduction remain targets until supported by appropriate evidence.

A small synthetic evaluation does not establish clinical performance.

## 24. Safety and privacy

- Use fictional prescriptions and packages for the demonstration.
- Preserve source wording for review.
- Route unclear instructions to a pharmacist or clinician.
- Require professional confirmation before publication.
- Keep prescription images and generated audio private.
- Enforce ownership server-side.
- Keep API credentials in backend configuration.
- Record who approved each plan revision.
- Use tested visual cues and reviewed language.
- Treat comprehension results as limited interaction measures.
- Obtain qualified review before any real patient use.

## 25. Three-minute demonstration

| Time | Action |
|---|---|
| 0:00–0:20 | Explain the patient’s difficulty reading instructions |
| 0:20–0:45 | Upload the fictional prescription |
| 0:45–1:15 | Resolve a flagged field and verify package identity |
| 1:15–1:40 | Review audio and publish |
| 1:40–2:00 | Open patient mode and play Tamil guidance |
| 2:00–2:35 | Let the judge answer Show Me, including a wrong selection |
| 2:35–3:00 | Show the help result and explain the three AI contributions |

Prepare supporting evidence for:

- Manual entry after Gemini failure.
- Reopening a published plan without another extraction request.
- Adaption evaluation and its actual integration status.

Keep a backup screen recording. Identify prepared content accurately if used.

## 26. Coding-assistant instructions

Give each assistant:

- This PRD.
- The current shared contract.
- The fictional fixture.
- The teammate’s assigned task.
- The existing files relevant to that task.

### Shared prompt

> Read PRD.md, contracts/openapi.json, the shared fixtures, and the existing implementation. Implement [assigned task] through the normal application flow. Follow the agreed API fields and error structure. Preserve professional approval, draft revisions, immutable publication, medication identity, and audio-version rules. Keep provider keys on the backend. Coordinate contract changes with their callers. Run the relevant checks and report changed files and unresolved issues.

Use one teammate to own each working branch and review generated changes before merging.

## 27. Pre-build checklist

- [ ] Confirm the event name and track.
- [ ] Confirm the actual build duration.
- [ ] Confirm the exact three-AI-tool rule.
- [ ] Test the selected Gemini model with an image.
- [ ] Test ElevenLabs Tamil output.
- [ ] Confirm Adaption access and accepted contribution.
- [ ] Check actual credits and API quotas.
- [ ] Assign all four owners.
- [ ] Freeze the initial schema and fixture.
- [ ] Verify the chosen hosting accounts.
- [ ] Identify a competent Tamil reviewer.

## 28. Final submission checklist

- [ ] Frontend and backend are deployed.
- [ ] Shared URL works on the judging device.
- [ ] Review and publication work end to end.
- [ ] Package identity is clear.
- [ ] Patient plan uses reviewed visual cues.
- [ ] Audio matches the current published instructions.
- [ ] Show Me records attempts and requests help.
- [ ] Manual extraction fallback works.
- [ ] Ownership and private storage checks pass.
- [ ] Adaption contribution is described accurately.
- [ ] Measured results include sample size and limitations.
- [ ] Secrets are absent from the repository.
- [ ] README contains local setup and deployment instructions.
- [ ] Backup video is ready.
- [ ] Full demonstration has been rehearsed twice.

## 29. Implementation references

Verify current API behavior, model access, limits, and account requirements before integration.

- Adaption documentation — https://docs.adaptionlabs.ai/
- Gemini documentation — https://ai.google.dev/gemini-api/docs
- Gemini rate limits — https://ai.google.dev/gemini-api/docs/rate-limits
- ElevenLabs TTS — https://elevenlabs.io/docs/overview/capabilities/text-to-speech
- FastAPI — https://fastapi.tiangolo.com/
- Supabase — https://supabase.com/docs
- Vercel — https://vercel.com/docs