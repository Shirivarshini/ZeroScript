from fastapi import Depends, File, Form, UploadFile

from app import models as m
from app import rules
from app.access import owned_plan
from app.auth import require_user
from app.deps import get_store
from app.errors import ApiError
from app.extraction import get_extractor, to_medications
from app.fixture_data import load
from app.images import read_image
from app.review import apply_edits
from app.routes import api_router
from app.store import PlanRow, StaleRevision, Store

router = api_router()
OWNED = [Depends(owned_plan)]  # for routes that are still sample data


def plan_response(row: PlanRow, store: Store) -> m.PlanResponse:
    plan = row.draft.model_copy(update={"status": rules.plan_status(row.draft, row.approved_revision)})
    photo_ids = [med.package_photo_id for med in plan.medications if med.package_photo_id]
    urls = {asset_id: store.signed_url(asset_id) for asset_id in photo_ids}
    return m.PlanResponse(
        plan=plan, blocking_issues=rules.blocking_issues(plan),
        source_url=store.signed_url(plan.source_file_id) if plan.source_file_id else None,
        package_urls={asset_id: url for asset_id, url in urls.items() if url})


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


def audio_asset(status: str) -> m.AudioAsset:
    return m.AudioAsset(id="demo-audio-a", instruction_id="demo-instruction-a", draft_revision=1,
                        script_hash="demo-hash", provider="elevenlabs", status=status,
                        url="/mock/audio-a.mp3")


@router.get("/plans", response_model=list[m.PlanSummary], operation_id="list_plans")
def list_plans(user_id: str = Depends(require_user), store: Store = Depends(get_store)):
    return [m.PlanSummary(id=r.id, reference_code=r.draft.reference_code,
                          status=rules.plan_status(r.draft, r.approved_revision), draft_revision=r.draft.draft_revision)
            for r in store.list_plans(user_id)]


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


@router.post("/plans/{plan_id}/audio", response_model=m.AudioAsset, operation_id="generate_audio", dependencies=OWNED)
def generate_audio(plan_id: str, data: m.AudioRequest):
    return audio_asset("generated")


@router.post("/audio/{audio_id}/approve", response_model=m.AudioAsset, operation_id="approve_audio")
def approve_audio(audio_id: str, data: m.Revision):
    return audio_asset("approved")


@router.post("/plans/{plan_id}/publish", response_model=m.Published, operation_id="publish", dependencies=OWNED)
def publish(plan_id: str, data: m.Revision):
    return m.Published(version_number=1)


@router.get("/plans/{plan_id}/patient", response_model=m.PatientView, operation_id="patient_view", dependencies=OWNED)
def patient_view(plan_id: str):
    return load("patient_view.json")


@router.post("/plans/{plan_id}/archive", response_model=m.Archived, operation_id="archive", dependencies=OWNED)
def archive(plan_id: str):
    return m.Archived(archived=True)
