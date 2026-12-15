from fastapi import Depends, File, Form, UploadFile

from app import models as m
from app import rules
from app.access import owned_plan
from app.audio import current_audio, is_approved, script_hash, snapshot, to_asset
from app.auth import require_user
from app.deps import get_store
from app.errors import ApiError
from app.extraction import get_extractor, to_medications
from app.images import read_image
from app.review import apply_edits
from app.routes import api_router
from app.store import PlanRow, StaleRevision, Store
from app.voice import get_voice

router = api_router()


def plan_facts(row: PlanRow, store: Store):
    """The recordings that still match the draft, the status that follows, the newest version."""
    current = {}
    if row.approved_revision == row.draft.draft_revision:
        current = current_audio(row.draft, store.list_audio(row.id))
    latest = store.latest_published(row.id)
    status = rules.plan_status(row.draft, row.approved_revision,
                               {key: is_approved(audio) for key, audio in current.items()},
                               latest.draft_revision if latest else None)
    return current, status, latest


def plan_response(row: PlanRow, store: Store) -> m.PlanResponse:
    current, status, latest = plan_facts(row, store)
    plan = row.draft.model_copy(update={"status": status})
    photo_ids = [med.package_photo_id for med in plan.medications if med.package_photo_id]
    urls = {asset_id: store.signed_url(asset_id) for asset_id in photo_ids}
    return m.PlanResponse(
        plan=plan, blocking_issues=rules.blocking_issues(plan),
        source_url=store.signed_url(plan.source_file_id) if plan.source_file_id else None,
        package_urls={asset_id: url for asset_id, url in urls.items() if url},
        audio=[to_asset(audio, store) for audio in current.values()],
        published_version=latest.version_number if latest else None, archived=row.archived)


def require_approved_plan(row: PlanRow) -> None:
    if row.approved_revision != row.draft.draft_revision:
        raise ApiError(422, "REVIEW_REQUIRED", "Approve the plan before recording.")


def require_revision(row: PlanRow, expected_revision: int) -> None:
    if row.draft.draft_revision != expected_revision:
        raise StaleRevision()


def save_with_image(row: PlanRow, store: Store, expected_revision: int, file: UploadFile,
                    kind: str, attach) -> PlanRow:
    """Store the image, point the draft at it, and remove it again if the save fails."""
    data, content_type, extension = read_image(file)
    asset_id = store.put_asset(row.id, row.owner_id, kind, data, content_type, extension)
    try:
        attach(row.draft, asset_id)
        return store.save_draft(row.id, expected_revision, row.draft)
    except Exception:
        store.delete_asset(asset_id)
        raise


@router.get("/plans", response_model=list[m.PlanSummary], operation_id="list_plans")
def list_plans(user_id: str = Depends(require_user), store: Store = Depends(get_store)):
    summaries = []
    for r in store.list_plans(user_id):
        _, status, latest = plan_facts(r, store)
        summaries.append(m.PlanSummary(
            id=r.id, reference_code=r.draft.reference_code, status=status,
            draft_revision=r.draft.draft_revision,
            published_version=latest.version_number if latest else None, archived=r.archived))
    return summaries


@router.post("/plans", response_model=m.PlanResponse, status_code=201, operation_id="create_plan")
def create_plan(data: m.CreatePlan, user_id: str = Depends(require_user),
                store: Store = Depends(get_store)):
    reference_code = data.reference_code.strip()
    if not reference_code:
        raise ApiError(422, "INVALID_INPUT", "Enter a reference code.",
                       field_ids=["reference_code"])
    return plan_response(store.create_plan(user_id, reference_code), store)


@router.get("/plans/{plan_id}", response_model=m.PlanResponse, operation_id="get_plan")
def get_plan(row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    return plan_response(row, store)


@router.post("/plans/{plan_id}/source", response_model=m.PlanResponse, operation_id="upload_source")
def upload_source(file: UploadFile = File(), expected_revision: int = Form(),
                  row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    require_revision(row, expected_revision)

    def attach(draft: m.PlanDraft, asset_id: str) -> None:
        draft.source_file_id = asset_id

    return plan_response(
        save_with_image(row, store, expected_revision, file, "source", attach), store)


@router.post("/plans/{plan_id}/package-photo", response_model=m.PlanResponse,
             operation_id="upload_package_photo")
def upload_package_photo(file: UploadFile = File(), medication_id: str = Form(),
                         expected_revision: int = Form(), row: PlanRow = Depends(owned_plan),
                         store: Store = Depends(get_store)):
    require_revision(row, expected_revision)
    if not any(med.id == medication_id for med in row.draft.medications):
        raise ApiError(404, "NOT_FOUND", "Medicine not found.", field_ids=["medication_id"])

    def attach(draft: m.PlanDraft, asset_id: str) -> None:
        med = next(med for med in draft.medications if med.id == medication_id)
        med.package_photo_id = asset_id
        med.identity_verified = False  # a new photo must be confirmed again

    return plan_response(
        save_with_image(row, store, expected_revision, file, "package", attach), store)


@router.post("/plans/{plan_id}/extract", response_model=m.PlanResponse, operation_id="extract")
def extract(data: m.Revision, row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store),
            extractor=Depends(get_extractor)):
    # Replaces the draft's medicines with a fresh reading of the prescription image.
    require_revision(row, data.expected_revision)
    if not row.draft.source_file_id:
        raise ApiError(422, "INVALID_INPUT", "Upload the prescription image first.")
    image, content_type = store.read_asset(row.draft.source_file_id)
    medications = to_medications(extractor.extract(image, content_type))
    draft = row.draft.model_copy(update={"medications": medications})
    # The save is conditional, so a reading that took too long cannot overwrite newer edits.
    return plan_response(store.save_draft(row.id, data.expected_revision, draft), store)


@router.patch("/plans/{plan_id}", response_model=m.PlanResponse, operation_id="save_plan")
def save_plan(data: m.PatchPlan, row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    require_revision(row, data.expected_revision)
    medications = apply_edits(row.draft.medications, data.medications)
    draft = row.draft.model_copy(update={"medications": medications})
    return plan_response(store.save_draft(row.id, data.expected_revision, draft), store)


@router.post("/plans/{plan_id}/verify", response_model=m.PlanResponse, operation_id="verify_plan")
def verify_plan(data: m.Revision, row: PlanRow = Depends(owned_plan),
                user_id: str = Depends(require_user), store: Store = Depends(get_store)):
    require_revision(row, data.expected_revision)
    blocking = rules.blocking_issues(row.draft)
    if blocking:
        raise ApiError(422, "REVIEW_REQUIRED", "Resolve the flagged items before approving.",
                       field_ids=[issue.field_id for issue in blocking])
    return plan_response(store.approve(row.id, data.expected_revision, user_id), store)


@router.post("/plans/{plan_id}/audio", response_model=m.AudioAsset, operation_id="generate_audio")
def generate_audio(data: m.AudioRequest, row: PlanRow = Depends(owned_plan),
                   store: Store = Depends(get_store), voice=Depends(get_voice)):
    require_revision(row, data.expected_revision)
    require_approved_plan(row)
    instruction = next((i for med in row.draft.medications for i in med.instructions
                        if i.id == data.instruction_id), None)
    if instruction is None:
        raise ApiError(404, "NOT_FOUND", "Instruction not found.", field_ids=["instruction_id"])
    digest = script_hash(instruction.spoken_script, row.draft.language, voice.config)

    audio = store.find_audio(row.id, instruction.id, digest)
    if audio is None:
        speech = voice.synthesize(instruction.spoken_script)
        latest = store.get_plan(row.id)
        # Keep the paid recording even if the plan moved on; it is reused if the words return.
        audio = store.add_audio(row.id, instruction.id, data.expected_revision, row.draft.language,
                                digest, voice.config, voice.provider, speech)
        require_revision(latest, data.expected_revision)
    elif audio.draft_revision != data.expected_revision:
        audio = store.reuse_audio(audio.id, data.expected_revision)
    return to_asset(audio, store)


@router.post("/audio/{audio_id}/approve", response_model=m.AudioAsset, operation_id="approve_audio")
def approve_audio(audio_id: str, data: m.Revision, user_id: str = Depends(require_user),
                  store: Store = Depends(get_store)):
    audio = store.get_audio(audio_id)
    if audio is None:
        raise ApiError(404, "NOT_FOUND", "Recording not found.")
    row = owned_plan(audio.plan_id, user_id, store)
    require_revision(row, data.expected_revision)
    require_approved_plan(row)
    if audio.instruction_id not in current_audio(row.draft, [audio]):
        raise StaleRevision()  # the recording is for an older version of the plan
    return to_asset(store.approve_audio(audio_id, data.expected_revision, user_id), store)


@router.post("/plans/{plan_id}/publish", response_model=m.Published, operation_id="publish")
def publish(data: m.Revision, row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    require_revision(row, data.expected_revision)
    existing = store.get_published(row.id, data.expected_revision)
    if existing:  # sending the same request again is safe
        return m.Published(version_number=existing.version_number)
    if row.archived:
        raise ApiError(422, "INVALID_INPUT", "This plan is archived.")
    require_approved_plan(row)
    blocking = rules.blocking_issues(row.draft)
    if blocking:
        raise ApiError(422, "REVIEW_REQUIRED", "Resolve the flagged items before publishing.",
                       field_ids=[issue.field_id for issue in blocking])
    current = current_audio(row.draft, store.list_audio(row.id))
    unheard = [f"{med.id}.instructions.{item.id}.audio" for med in row.draft.medications
               for item in med.instructions
               if item.id not in current or not is_approved(current[item.id])]
    if unheard:
        raise ApiError(422, "REVIEW_REQUIRED", "Every sentence needs an approved recording.",
                       field_ids=unheard)
    created = store.publish(row.id, data.expected_revision, snapshot(row.draft, current))
    return m.Published(version_number=created.version_number)


@router.get("/plans/{plan_id}/patient", response_model=m.PatientView, operation_id="patient_view")
def patient_view(row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    latest = None if row.archived else store.latest_published(row.id)
    if latest is None:
        raise ApiError(404, "NOT_FOUND", "Nothing is published for this plan.")
    medications = []
    for med in latest.payload["medications"]:
        photo = store.signed_url(med["package_photo_id"])
        items = [(item, store.audio_url(item["audio_path"])) for item in med["instructions"]]
        if not photo or not all(url for _, url in items):
            raise ApiError(503, "PROVIDER_UNAVAILABLE", "A file for this plan is missing.",
                           retryable=True)
        medications.append(m.PatientMedication(id=med["id"], package_photo_url=photo, instructions=[
            m.PatientInstruction(id=item["id"], quantity=item["quantity"], unit=item["unit"],
                                 time_period=item["time_period"],
                                 meal_relation=item["meal_relation"], audio_url=url)
            for item, url in items]))
    return m.PatientView(version_id=latest.id, version_number=latest.version_number,
                         medications=medications)


@router.get("/plans/{plan_id}/versions", response_model=list[m.PublishedVersion], operation_id="list_versions")
def list_versions(row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    """Published versions of this plan, oldest first. Each one is an unchangeable snapshot."""
    return [m.PublishedVersion(
        version_number=item.version_number, draft_revision=item.draft_revision,
        medicine_count=len(item.payload.get("medications", [])),
        instruction_count=sum(len(med.get("instructions", [])) for med in item.payload.get("medications", [])))
        for item in sorted(store.list_published(row.id), key=lambda item: item.version_number)]


@router.post("/plans/{plan_id}/archive", response_model=m.Archived, operation_id="archive")
def archive(row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    store.archive(row.id)
    return m.Archived(archived=True)
