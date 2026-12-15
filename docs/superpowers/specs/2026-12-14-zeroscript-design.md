# ZeroScript: build design (2 people, 8 hours)

Read with `PRD.md`. The PRD still governs behaviour; this file records what differs or was missing.
Items marked **(call)** were filled in by the assistant and are open to change.

## Intent
Ship the PRD's P0 journey, deployed, with two people: upload a fictional prescription, review it,
publish, play Tamil audio in a text-free patient view, run Show Me with one wrong answer and recovery.

**Non-goals:** everything in PRD 5.2 and 5.3, dose tracking, reminders.
**Failure even if it runs:** unreviewed instructions reaching the patient view, audio that does not
match the published plan, or written text in the patient plan.

## Approaches considered
| Option | Trade-off |
|---|---|
| **A. Split by layer (chosen)** | Clear file ownership for two assistants that cannot see each other's work. Mismatches can surface late. |
| B. Split by journey | Each half demos alone. Shared database and contract files; pharmacist side much heavier. |

## Ownership
| Owner | Folders | Work |
|---|---|---|
| **Server** (Claude Pro) | `backend/`, `supabase/`, `contracts/`, `fixtures/` | API, database, auth, publishing rules, Gemini, ElevenLabs, server deploy |
| **Screens** (ChatGPT Plus) | `frontend/` | Pharmacist and patient screens, symbols, playback, Show Me, website deploy |

- Only the Server owner edits the contract. Screens asks for changes, then regenerates types.
- Screens never hand-writes API types; they are generated from `contracts/openapi.json`.
- Screens runs on the fixture behind one switch until the server is live (by hour 2).
- Tasks are small and self-contained, so either person can take over if a usage limit is hit.

## First 30 minutes (both)
1. Create the GitHub repo and the Supabase, Vercel, Render **(call)**, Gemini and ElevenLabs accounts.
2. Test one Gemini image request and one Tamil ElevenLabs clip with the real keys.
3. Confirm the three-AI-tool rule and name the Tamil reviewer.
4. Freeze the contract and fixture.

## Trims to the PRD
- **Adaption:** built only if the event rule requires it. If it must be live in the product, test access first.
- **No idempotency-key records.** One database rule allows a single published version per plan and
  revision; publishing again returns it. Audio is reused when instruction, script and voice match.
- **Active version** = the newest published version of a plan that is not archived **(call)**.
  Publishing is then one insert, with no separate pointer to keep in step.
- Pharmacist screens stay plain; polish goes to the patient view.

## Gaps in the PRD, filled
**Routes added (call):**
- `GET /api/plans`: dashboard list.
- `GET /api/plans/{plan_id}/checks`: results screen (first answers, retries, help requests).
- Private images and audio need no new route: responses carry short-lived signed links.

**Fixed Tamil clips (call).** Made once, checked by the Tamil reviewer, shipped with the website:
symbol introduction; "which medicine do you take in the morning / afternoon / at night?";
"when do you take this?"; "try again"; "ask your pharmacist". Seven clips. Only instruction
recordings go through per-plan generation and approval.

**Show Me questions (call):**
1. Spoken time of day, choose the package. Prefer a time with exactly one medicine; if none, any
   medicine due then is correct. One fictional decoy package is always among the choices.
2. Show one package, choose sunrise, sun or moon. Any time that medicine is due is correct.

Meal cues are shown and spoken on the plan but not quizzed.

**Scripts (call).** Built from reviewed Tamil templates using quantity, unit, time and meal; the
pharmacist can edit. The medicine name is not spoken: the highlighted photograph identifies it.

**Duration (call).** The PRD gives no picture for it, so it is neither shown nor spoken. The publish
screen tells the pharmacist to explain it in person.

**Blocking issues (call)** are computed by the server from the fields, not trusted from a stored list.

## Rules the server enforces
- Any content change, including a new image, raises `draft_revision` and clears approval.
- Saves carry `expected_revision`; a mismatch returns 409. Late extraction is rejected the same way.
- Publish requires: all fields resolved, identities and photos confirmed, professional approval and
  matching approved audio for the current revision.
- Every access checks plan ownership. Keys stay on the server.

## Gates
| Hour | Must work |
|---|---|
| 1 | Deployed website loads a plan from the deployed server |
| 2 | Upload and extraction give an editable draft |
| 4 | Reviewed plan publishes with matching audio |
| 5 | Show Me works end to end |
| 6 | Feature freeze |
| 8 | Full journey passed twice on the demo device; backup video recorded |

If behind, cut in this order: Adaption (only if the rule allows), results screen detail, manual-entry
polish. Never cut review, package identity, matching audio or Show Me.

## Checks
Automated server tests for the six priorities in PRD 22. Tamil meaning and picture understanding
are checked by people.

## Left to the builder
Code structure inside each folder, table layout, component design, symbol artwork, and the Gemini
model name (set by environment variable).
