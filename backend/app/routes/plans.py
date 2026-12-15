from fastapi import File, Form, UploadFile

from app import models as m
from app.fixture_data import load
from app.routes import api_router

router = api_router()


def plan_response():
    return load("plan_response.json")


def audio_asset(status: str) -> m.AudioAsset:
    return m.AudioAsset(id="demo-audio-a", instruction_id="demo-instruction-a", draft_revision=1,
                        script_hash="demo-hash", provider="elevenlabs", status=status,
                        url="/mock/audio-a.mp3")


@router.get("/plans", response_model=list[m.PlanSummary], operation_id="list_plans")
def list_plans():
    return load("plans.json")


@router.post("/plans", response_model=m.PlanResponse, status_code=201, operation_id="create_plan")
def create_plan(data: m.CreatePlan):
    return plan_response()


@router.get("/plans/{plan_id}", response_model=m.PlanResponse, operation_id="get_plan")
def get_plan(plan_id: str):
    return plan_response()


@router.post("/plans/{plan_id}/source", response_model=m.PlanResponse, operation_id="upload_source")
def upload_source(plan_id: str, file: UploadFile = File(), expected_revision: int = Form()):
    return plan_response()


@router.post("/plans/{plan_id}/package-photo", response_model=m.PlanResponse,
             operation_id="upload_package_photo")
def upload_package_photo(plan_id: str, file: UploadFile = File(), medication_id: str = Form(),
                         expected_revision: int = Form()):
    return plan_response()


@router.post("/plans/{plan_id}/extract", response_model=m.PlanResponse, operation_id="extract")
def extract(plan_id: str, data: m.Revision):
    return plan_response()


@router.patch("/plans/{plan_id}", response_model=m.PlanResponse, operation_id="save_plan")
def save_plan(plan_id: str, data: m.PatchPlan):
    return plan_response()


@router.post("/plans/{plan_id}/verify", response_model=m.PlanResponse, operation_id="verify_plan")
def verify_plan(plan_id: str, data: m.Revision):
    return plan_response()


@router.post("/plans/{plan_id}/audio", response_model=m.AudioAsset, operation_id="generate_audio")
def generate_audio(plan_id: str, data: m.AudioRequest):
    return audio_asset("generated")


@router.post("/audio/{audio_id}/approve", response_model=m.AudioAsset, operation_id="approve_audio")
def approve_audio(audio_id: str, data: m.Revision):
    return audio_asset("approved")


@router.post("/plans/{plan_id}/publish", response_model=m.Published, operation_id="publish")
def publish(plan_id: str, data: m.Revision):
    return m.Published(version_number=1)


@router.get("/plans/{plan_id}/patient", response_model=m.PatientView, operation_id="patient_view")
def patient_view(plan_id: str):
    return load("patient_view.json")


@router.post("/plans/{plan_id}/archive", response_model=m.Archived, operation_id="archive")
def archive(plan_id: str):
    return m.Archived(archived=True)
