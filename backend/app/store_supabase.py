"""Store backed by Supabase Postgres and a private Storage bucket (service-role key)."""
from datetime import datetime, timezone

from postgrest import APIError
from supabase import Client

from app.models import PlanDraft
from app.store import (SIGNED_URL_SECONDS, AudioRow, CheckRow, PlanRow, PublishedRow, StaleRevision,
                       new_id)

BUCKET = "private"


def _row(data: dict) -> PlanRow:
    draft = PlanDraft.model_validate(data["draft"]).model_copy(
        update={"draft_revision": data["draft_revision"]})
    return PlanRow(id=data["id"], owner_id=data["owner_id"], draft=draft,
                   approved_revision=data["approved_revision"],
                   archived=data["archived_at"] is not None)


def _published(data: dict) -> PublishedRow:
    return PublishedRow(**{name: data[name] for name in PublishedRow.__dataclass_fields__})


def _check(data: dict) -> CheckRow:
    return CheckRow(**{name: data[name] for name in CheckRow.__dataclass_fields__})


def _audio(data: dict) -> AudioRow:
    return AudioRow(**{name: data[name] for name in AudioRow.__dataclass_fields__})


class SupabaseStore:
    def __init__(self, client: Client):
        self.client = client

    def _table(self, name: str):
        return self.client.table(name)

    def create_plan(self, owner_id, reference_code):
        draft = PlanDraft(id=new_id(), reference_code=reference_code)
        data = self._table("plans").insert({
            "id": draft.id, "owner_id": owner_id, "reference_code": reference_code,
            "draft": draft.model_dump(mode="json"), "draft_revision": 1,
        }).execute().data
        return _row(data[0])

    def list_plans(self, owner_id):
        data = self._table("plans").select("*").eq("owner_id", owner_id).order(
            "created_at", desc=True).execute().data
        return [_row(item) for item in data]

    def get_plan(self, plan_id):
        data = self._table("plans").select("*").eq("id", plan_id).limit(1).execute().data
        return _row(data[0]) if data else None

    def save_draft(self, plan_id, expected_revision, draft):
        revision = expected_revision + 1
        saved = draft.model_copy(update={"draft_revision": revision})
        # One conditional update, so two saves of the same revision cannot both win.
        data = self._table("plans").update({
            "draft": saved.model_dump(mode="json"), "draft_revision": revision,
            "approved_revision": None,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }).eq("id", plan_id).eq("draft_revision", expected_revision).execute().data
        if not data:
            raise StaleRevision()
        return _row(data[0])

    def put_asset(self, plan_id, owner_id, kind, data, content_type, extension):
        asset_id = new_id()
        path = f"{plan_id}/{asset_id}.{extension}"
        bucket = self.client.storage.from_(BUCKET)
        bucket.upload(path, data, {"content-type": content_type})
        try:
            self._table("assets").insert({
                "id": asset_id, "plan_id": plan_id, "owner_id": owner_id, "kind": kind,
                "path": path, "content_type": content_type,
            }).execute()
        except Exception:
            bucket.remove([path])
            raise
        return asset_id

    def _path(self, asset_id: str) -> str | None:
        data = self._table("assets").select("path").eq("id", asset_id).limit(1).execute().data
        return data[0]["path"] if data else None

    def delete_asset(self, asset_id):
        path = self._path(asset_id)
        if path:
            self.client.storage.from_(BUCKET).remove([path])
            self._table("assets").delete().eq("id", asset_id).execute()

    def signed_url(self, asset_id):
        path = self._path(asset_id)
        if not path:
            return None
        return self.client.storage.from_(BUCKET).create_signed_url(
            path, SIGNED_URL_SECONDS)["signedURL"]

    def read_asset(self, asset_id):
        found = self._table("assets").select("path,content_type").eq("id", asset_id).limit(1).execute().data
        data = self.client.storage.from_(BUCKET).download(found[0]["path"])
        return data, found[0]["content_type"]

    def approve(self, plan_id, expected_revision, reviewer_id):
        now = datetime.now(timezone.utc).isoformat()
        # The record first: a plan is never marked approved without saying who approved it.
        self._table("verifications").upsert({
            "plan_id": plan_id, "draft_revision": expected_revision,
            "reviewer_id": reviewer_id, "approved_at": now,
        }, on_conflict="plan_id,draft_revision").execute()
        data = self._table("plans").update(
            {"approved_revision": expected_revision, "updated_at": now}
        ).eq("id", plan_id).eq("draft_revision", expected_revision).execute().data
        if not data:
            raise StaleRevision()
        return _row(data[0])

    def _audio_rows(self, **filters) -> list[AudioRow]:
        query = self._table("audio_assets").select("*")
        for column, value in filters.items():
            query = query.eq(column, value)
        return [_audio(item) for item in query.execute().data]

    def find_audio(self, plan_id, instruction_id, script_hash):
        found = self._audio_rows(plan_id=plan_id, instruction_id=instruction_id,
                                 script_hash=script_hash)
        return found[0] if found else None

    def get_audio(self, audio_id):
        found = self._audio_rows(id=audio_id)
        return found[0] if found else None

    def list_audio(self, plan_id):
        return self._audio_rows(plan_id=plan_id)

    def add_audio(self, plan_id, instruction_id, draft_revision, language, script_hash,
                  voice_config, provider, data):
        audio_id = new_id()
        path = f"{plan_id}/audio/{audio_id}.mp3"
        bucket = self.client.storage.from_(BUCKET)
        bucket.upload(path, data, {"content-type": "audio/mpeg"})
        try:
            saved = self._table("audio_assets").insert({
                "id": audio_id, "plan_id": plan_id, "instruction_id": instruction_id,
                "draft_revision": draft_revision, "language": language,
                "script_hash": script_hash, "voice_config": voice_config,
                "provider": provider, "path": path, "status": "generated",
            }).execute().data
        except APIError as error:
            bucket.remove([path])
            if error.code == "23505":  # the same recording was saved a moment ago
                return self.find_audio(plan_id, instruction_id, script_hash)
            raise
        return _audio(saved[0])

    def reuse_audio(self, audio_id, draft_revision):
        data = self._table("audio_assets").update({
            "draft_revision": draft_revision, "status": "generated",
            "approved_revision": None, "approved_by": None,
        }).eq("id", audio_id).execute().data
        return _audio(data[0])

    def approve_audio(self, audio_id, draft_revision, reviewer_id):
        data = self._table("audio_assets").update({
            "status": "approved", "approved_revision": draft_revision, "approved_by": reviewer_id,
        }).eq("id", audio_id).eq("draft_revision", draft_revision).execute().data
        if not data:
            raise StaleRevision()
        return _audio(data[0])

    def audio_url(self, path):
        return self.client.storage.from_(BUCKET).create_signed_url(
            path, SIGNED_URL_SECONDS)["signedURL"]

    def get_published(self, plan_id, draft_revision):
        data = self._table("published_versions").select("*").eq("plan_id", plan_id).eq(
            "draft_revision", draft_revision).limit(1).execute().data
        return _published(data[0]) if data else None

    def latest_published(self, plan_id):
        data = self._table("published_versions").select("*").eq("plan_id", plan_id).order(
            "version_number", desc=True).limit(1).execute().data
        return _published(data[0]) if data else None

    def publish(self, plan_id, draft_revision, payload):
        for _ in range(3):
            top = self._table("published_versions").select("version_number").eq(
                "plan_id", plan_id).order("version_number", desc=True).limit(1).execute().data
            number = (top[0]["version_number"] if top else 0) + 1
            try:
                saved = self._table("published_versions").insert({
                    "id": new_id(), "plan_id": plan_id, "draft_revision": draft_revision,
                    "version_number": number, "payload": payload}).execute().data
                return _published(saved[0])
            except APIError as error:
                if error.code != "23505":
                    raise
                # This revision was published a moment ago, or another version took the number.
                existing = self.get_published(plan_id, draft_revision)
                if existing:
                    return existing
        raise RuntimeError("could not number the new version")

    def archive(self, plan_id):
        self._table("plans").update({
            "archived_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }).eq("id", plan_id).execute()

    def list_published(self, plan_id):
        data = self._table("published_versions").select("*").eq("plan_id", plan_id).execute().data
        return [_published(item) for item in data]

    def create_check(self, plan_id, version_id, questions):
        data = self._table("check_sessions").insert({
            "id": new_id(), "plan_id": plan_id, "version_id": version_id, "questions": questions,
        }).execute().data
        return _check(data[0])

    def get_check(self, check_id):
        data = self._table("check_sessions").select("*").eq("id", check_id).limit(1).execute().data
        return _check(data[0]) if data else None

    def list_checks(self, plan_id):
        data = self._table("check_sessions").select("*").eq("plan_id", plan_id).order(
            "started_at").execute().data
        return [_check(item) for item in data]

    def save_check(self, check_id, attempts, completed_at):
        # A single patient on one device, so the answers are saved as they were last read.
        update = {"attempts": attempts}
        if completed_at:
            update["completed_at"] = completed_at
        self._table("check_sessions").update(update).eq("id", check_id).execute()
