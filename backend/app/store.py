"""Where plans and private files live. MemoryStore is for tests and local runs."""
import copy
import threading
from datetime import datetime, timezone
import uuid
from dataclasses import dataclass, replace
from typing import Protocol

from app.models import PlanDraft

SIGNED_URL_SECONDS = 3600


class StaleRevision(Exception):
    """The draft changed since the caller read it."""


@dataclass
class PlanRow:
    id: str
    owner_id: str
    draft: PlanDraft          # draft.draft_revision always matches the stored revision
    approved_revision: int | None = None
    archived: bool = False


@dataclass
class AudioRow:
    id: str
    plan_id: str
    instruction_id: str
    draft_revision: int
    language: str
    script_hash: str
    voice_config: str
    provider: str
    path: str
    approved_revision: int | None = None


@dataclass
class PublishedRow:
    id: str
    plan_id: str
    draft_revision: int
    version_number: int
    payload: dict


@dataclass
class CheckRow:
    id: str
    plan_id: str
    version_id: str
    questions: list[dict]      # includes the right answers: never sent to the patient
    attempts: list[dict]
    started_at: str
    completed_at: str | None = None


class Store(Protocol):
    def create_plan(self, owner_id: str, reference_code: str) -> PlanRow: ...
    def list_plans(self, owner_id: str) -> list[PlanRow]: ...
    def get_plan(self, plan_id: str) -> PlanRow | None: ...
    def save_draft(self, plan_id: str, expected_revision: int, draft: PlanDraft) -> PlanRow:
        """Save only if the revision still matches; raise it and clear approval."""
        ...
    def put_asset(self, plan_id: str, owner_id: str, kind: str, data: bytes,
                  content_type: str, extension: str) -> str: ...
    def delete_asset(self, asset_id: str) -> None: ...
    def signed_url(self, asset_id: str) -> str | None: ...
    def read_asset(self, asset_id: str) -> tuple[bytes, str]: ...
    def approve(self, plan_id: str, expected_revision: int, reviewer_id: str) -> PlanRow:
        """Record the reviewer's approval of exactly this revision."""
        ...
    def find_audio(self, plan_id: str, instruction_id: str, script_hash: str) -> AudioRow | None: ...
    def get_audio(self, audio_id: str) -> AudioRow | None: ...
    def list_audio(self, plan_id: str) -> list[AudioRow]: ...
    def add_audio(self, plan_id: str, instruction_id: str, draft_revision: int, language: str,
                  script_hash: str, voice_config: str, provider: str, data: bytes) -> AudioRow: ...
    def reuse_audio(self, audio_id: str, draft_revision: int) -> AudioRow:
        """Move a recording to a newer revision. It must be listened to and approved again."""
        ...
    def approve_audio(self, audio_id: str, draft_revision: int, reviewer_id: str) -> AudioRow: ...
    def audio_url(self, path: str) -> str: ...
    def publish(self, plan_id: str, draft_revision: int, payload: dict) -> PublishedRow:
        """Add the next version, or return the one already made for this revision."""
        ...
    def get_published(self, plan_id: str, draft_revision: int) -> PublishedRow | None: ...
    def latest_published(self, plan_id: str) -> PublishedRow | None: ...
    def archive(self, plan_id: str) -> None: ...
    def list_published(self, plan_id: str) -> list[PublishedRow]: ...
    def create_check(self, plan_id: str, version_id: str, questions: list[dict]) -> CheckRow: ...
    def get_check(self, check_id: str) -> CheckRow | None: ...
    def list_checks(self, plan_id: str) -> list[CheckRow]:
        """Oldest first."""
        ...
    def save_check(self, check_id: str, attempts: list[dict], completed_at: str | None) -> None: ...


def new_id() -> str:
    return uuid.uuid4().hex


class MemoryStore:
    def __init__(self):
        self._plans: dict[str, PlanRow] = {}
        self._assets: dict[str, tuple[str, bytes, str]] = {}
        self._lock = threading.Lock()
        self.verifications: list[tuple[str, int, str]] = []
        self._audio: dict[str, AudioRow] = {}
        self._published: list[PublishedRow] = []
        self._checks: dict[str, CheckRow] = {}

    def _copy(self, row: PlanRow) -> PlanRow:
        return replace(row, draft=row.draft.model_copy(deep=True))

    def add_plan(self, owner_id: str, draft: PlanDraft) -> PlanRow:
        row = PlanRow(id=draft.id, owner_id=owner_id, draft=draft.model_copy(deep=True))
        self._plans[row.id] = row
        return self._copy(row)

    def create_plan(self, owner_id, reference_code):
        return self.add_plan(owner_id, PlanDraft(id=new_id(), reference_code=reference_code))

    def list_plans(self, owner_id):
        return [self._copy(r) for r in self._plans.values() if r.owner_id == owner_id]

    def get_plan(self, plan_id):
        row = self._plans.get(plan_id)
        return self._copy(row) if row else None

    def save_draft(self, plan_id, expected_revision, draft):
        with self._lock:
            row = self._plans.get(plan_id)
            if row is None or row.draft.draft_revision != expected_revision:
                raise StaleRevision()
            row.draft = draft.model_copy(deep=True, update={"draft_revision": expected_revision + 1})
            row.approved_revision = None
            return self._copy(row)

    def put_asset(self, plan_id, owner_id, kind, data, content_type, extension):
        asset_id = new_id()
        self._assets[asset_id] = (f"{plan_id}/{asset_id}.{extension}", data, content_type)
        return asset_id

    def delete_asset(self, asset_id):
        self._assets.pop(asset_id, None)

    def signed_url(self, asset_id):
        asset = self._assets.get(asset_id)
        return f"memory://{asset[0]}" if asset else None

    def read_asset(self, asset_id):
        _, data, content_type = self._assets[asset_id]
        return data, content_type

    def approve(self, plan_id, expected_revision, reviewer_id):
        with self._lock:
            row = self._plans.get(plan_id)
            if row is None or row.draft.draft_revision != expected_revision:
                raise StaleRevision()
            row.approved_revision = expected_revision
            self.verifications.append((plan_id, expected_revision, reviewer_id))
            return self._copy(row)

    def find_audio(self, plan_id, instruction_id, script_hash):
        key = (plan_id, instruction_id, script_hash)
        return next((replace(r) for r in self._audio.values()
                     if (r.plan_id, r.instruction_id, r.script_hash) == key), None)

    def get_audio(self, audio_id):
        row = self._audio.get(audio_id)
        return replace(row) if row else None

    def list_audio(self, plan_id):
        return [replace(r) for r in self._audio.values() if r.plan_id == plan_id]

    def add_audio(self, plan_id, instruction_id, draft_revision, language, script_hash,
                  voice_config, provider, data):
        with self._lock:
            existing = self.find_audio(plan_id, instruction_id, script_hash)
            if existing:
                return existing
            audio_id = new_id()
            row = AudioRow(audio_id, plan_id, instruction_id, draft_revision, language,
                           script_hash, voice_config, provider, f"{plan_id}/audio/{audio_id}.mp3")
            self._audio[audio_id] = row
            return replace(row)

    def reuse_audio(self, audio_id, draft_revision):
        row = self._audio[audio_id]
        row.draft_revision, row.approved_revision = draft_revision, None
        return replace(row)

    def approve_audio(self, audio_id, draft_revision, reviewer_id):
        with self._lock:
            row = self._audio.get(audio_id)
            if row is None or row.draft_revision != draft_revision:
                raise StaleRevision()
            row.approved_revision = draft_revision
            return replace(row)

    def audio_url(self, path):
        return f"memory://{path}"

    def publish(self, plan_id, draft_revision, payload):
        with self._lock:
            existing = self.get_published(plan_id, draft_revision)
            if existing:
                return existing
            number = 1 + max((v.version_number for v in self._published if v.plan_id == plan_id),
                             default=0)
            row = PublishedRow(new_id(), plan_id, draft_revision, number, copy.deepcopy(payload))
            self._published.append(row)
            return copy.deepcopy(row)

    def get_published(self, plan_id, draft_revision):
        return next((copy.deepcopy(v) for v in self._published
                     if (v.plan_id, v.draft_revision) == (plan_id, draft_revision)), None)

    def latest_published(self, plan_id):
        mine = [v for v in self._published if v.plan_id == plan_id]
        return copy.deepcopy(max(mine, key=lambda v: v.version_number)) if mine else None

    def archive(self, plan_id):
        self._plans[plan_id].archived = True

    def list_published(self, plan_id):
        return [copy.deepcopy(v) for v in self._published if v.plan_id == plan_id]

    def create_check(self, plan_id, version_id, questions):
        row = CheckRow(new_id(), plan_id, version_id, copy.deepcopy(questions), [],
                       datetime.now(timezone.utc).isoformat())
        self._checks[row.id] = row
        return copy.deepcopy(row)

    def get_check(self, check_id):
        row = self._checks.get(check_id)
        return copy.deepcopy(row) if row else None

    def list_checks(self, plan_id):
        return [copy.deepcopy(c) for c in self._checks.values() if c.plan_id == plan_id]

    def save_check(self, check_id, attempts, completed_at):
        with self._lock:
            row = self._checks[check_id]
            row.attempts = copy.deepcopy(attempts)
            row.completed_at = row.completed_at or completed_at

    # test helpers
    def published_count(self, plan_id: str) -> int:
        return sum(1 for v in self._published if v.plan_id == plan_id)

    def asset_count(self) -> int:
        return len(self._assets)

    def set_approved(self, plan_id: str, revision: int) -> None:
        self._plans[plan_id].approved_revision = revision
