"""Store backed by Supabase Postgres and a private Storage bucket (service-role key)."""
from datetime import datetime, timezone

from supabase import Client

from app.models import PlanDraft
from app.store import SIGNED_URL_SECONDS, PlanRow, StaleRevision, new_id

BUCKET = "private"


def _row(data: dict) -> PlanRow:
    draft = PlanDraft.model_validate(data["draft"]).model_copy(
        update={"draft_revision": data["draft_revision"]})
    return PlanRow(id=data["id"], owner_id=data["owner_id"], draft=draft,
                   approved_revision=data["approved_revision"],
                   archived=data["archived_at"] is not None)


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
