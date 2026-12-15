import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.auth import get_verifier
from app.deps import get_store
from app.main import app
from app.store import StaleRevision
from conftest import image_bytes

A = {"Authorization": "Bearer test-token"}
B = {"Authorization": "Bearer other-token"}
P = "/api/plans/demo-plan-001"
client = TestClient(app)


def upload(path=P + "/source", data=None, revision=1, headers=A, **form):
    content = image_bytes() if data is None else data
    return client.post(path, headers=headers, files={"file": ("x.png", content, "image/png")},
                       data={"expected_revision": str(revision), **form})


def code(response):
    return response.status_code, response.json()["error"]["code"]


def test_created_plan_is_empty_blocked_and_private_to_its_owner():
    created = client.post("/api/plans", headers=A, json={"reference_code": "NEW-1"})
    assert created.status_code == 201
    body = created.json()
    assert body["plan"]["medications"] == []
    assert body["plan"]["status"] == "draft"
    assert [i["code"] for i in body["blocking_issues"]] == ["NO_MEDICATIONS"]
    mine = [p["reference_code"] for p in client.get("/api/plans", headers=A).json()]
    assert sorted(mine) == ["DEMO-001", "NEW-1"]
    assert client.get("/api/plans", headers=B).json() == []


def test_blank_reference_code_is_rejected():
    response = client.post("/api/plans", headers=A, json={"reference_code": "   "})
    assert code(response) == (422, "INVALID_INPUT")


@pytest.mark.parametrize("method,path,body", [
    ("GET", P, None),
    ("POST", P + "/extract", {"expected_revision": 1}),
    ("PATCH", P, {"expected_revision": 1, "medications": []}),
    ("POST", P + "/verify", {"expected_revision": 1}),
    ("POST", P + "/audio", {"expected_revision": 1, "instruction_id": "i"}),
    ("POST", P + "/publish", {"expected_revision": 1}),
    ("GET", P + "/patient", None),
    ("POST", P + "/checks", None),
    ("GET", P + "/checks", None),
    ("POST", P + "/archive", None),
])
def test_another_account_is_refused(method, path, body):
    assert code(client.request(method, path, headers=B, json=body)) == (403, "FORBIDDEN")


def test_another_account_cannot_upload(store):
    assert code(upload(headers=B)) == (403, "FORBIDDEN")
    assert code(upload(P + "/package-photo", headers=B, medication_id="demo-med-a")) == (403, "FORBIDDEN")
    assert store.asset_count() == 0


def test_unknown_plan_is_not_found():
    assert code(client.get("/api/plans/nope", headers=A)) == (404, "NOT_FOUND")


def test_bad_token_is_refused():
    assert code(client.get(P, headers={"Authorization": "Bearer forged"})) == (401, "AUTH_REQUIRED")


@pytest.mark.parametrize("fmt", ["PNG", "JPEG"])
def test_source_upload_raises_revision_and_returns_a_signed_link(fmt):
    response = upload(data=image_bytes(fmt))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["plan"]["draft_revision"] == 2
    assert body["plan"]["status"] == "review_required"
    assert body["source_url"].startswith("memory://")
    assert client.get(P, headers=A).json()["plan"]["source_file_id"] == body["plan"]["source_file_id"]


def test_package_photo_attaches_to_its_medicine_and_needs_reconfirming(store):
    row = store.get_plan("demo-plan-001")
    row.draft.medications[0].identity_verified = True
    store.save_draft(row.id, 1, row.draft)
    body = upload(P + "/package-photo", revision=2, medication_id="demo-med-a").json()
    first, second = body["plan"]["medications"]
    assert first["identity_verified"] is False
    assert body["package_urls"][first["package_photo_id"]].startswith("memory://")
    assert second["package_photo_id"] == "fixture-package-b"


def test_photo_for_an_unknown_medicine_is_not_found(store):
    response = upload(P + "/package-photo", medication_id="nope")
    assert code(response) == (404, "NOT_FOUND")
    assert store.asset_count() == 0


def test_new_image_clears_approval(store):
    store.set_approved("demo-plan-001", 1)
    upload()
    assert store.get_plan("demo-plan-001").approved_revision is None


def test_stale_revision_is_refused_and_leaves_no_file(store):
    upload()
    assert code(upload(revision=1)) == (409, "STALE_REVISION")
    assert store.asset_count() == 1


def test_save_that_loses_a_race_removes_its_file(store, monkeypatch):
    def lose(*args):
        raise StaleRevision()

    monkeypatch.setattr(store, "save_draft", lose)
    assert code(upload()) == (409, "STALE_REVISION")
    assert store.asset_count() == 0


def test_store_rejects_a_stale_save(store):
    draft = store.get_plan("demo-plan-001").draft
    store.save_draft("demo-plan-001", 1, draft)
    with pytest.raises(StaleRevision):
        store.save_draft("demo-plan-001", 1, draft)


@pytest.mark.parametrize("data,expected", [
    (b"not an image", (422, "INVALID_INPUT")),
    (b"", (422, "INVALID_INPUT")),
    (image_bytes("GIF"), (422, "INVALID_INPUT")),
    (image_bytes("PNG", (64, 64))[:60], (422, "INVALID_INPUT")),
    (image_bytes("JPEG", (64, 64))[:200], (422, "INVALID_INPUT")),
    (image_bytes() + b"0" * (5 * 1024 * 1024), (413, "FILE_TOO_LARGE")),
], ids=["text", "empty", "gif", "cut-png", "cut-jpeg", "too-large"])
def test_bad_files_are_refused(store, data, expected):
    assert code(upload(data=data)) == expected
    assert store.asset_count() == 0


def test_server_without_supabase_settings_refuses_everyone(monkeypatch):
    app.dependency_overrides.clear()
    for name in ("APP_MODE", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"):
        monkeypatch.delenv(name, raising=False)
    get_store.cache_clear()
    get_verifier.cache_clear()
    assert code(client.get(P, headers=A)) == (503, "PROVIDER_UNAVAILABLE")


def test_small_file_with_huge_dimensions_is_refused(store):
    """A few kilobytes of PNG can unpack to hundreds of megabytes."""
    out = io.BytesIO()
    Image.new("1", (8000, 8000)).save(out, "PNG")
    assert len(out.getvalue()) < 100_000
    assert code(upload(data=out.getvalue())) == (422, "INVALID_INPUT")
    assert store.asset_count() == 0
