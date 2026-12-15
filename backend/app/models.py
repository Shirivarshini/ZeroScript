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
    archived: bool = False

class PlanSummary(BaseModel):
    id: str
    reference_code: str
    status: Status
    draft_revision: int
    published_version: int | None = None
    archived: bool = False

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


# Request and simple response bodies

class CreatePlan(BaseModel):
    reference_code: str

class Revision(BaseModel):
    expected_revision: int

class PatchPlan(Revision):
    medications: list[Medication] = Field(max_length=3)

class AudioRequest(Revision):
    instruction_id: str

class Published(BaseModel):
    version_number: int

class PublishedVersion(BaseModel):
    version_number: int
    draft_revision: int
    medicine_count: int
    instruction_count: int

class Archived(BaseModel):
    archived: bool

class Health(BaseModel):
    ok: bool

class ErrorBody(BaseModel):
    code: str
    message: str
    field_ids: list[str] = []
    retryable: bool = False

class ErrorResponse(BaseModel):
    error: ErrorBody
