import json

import pytest
from fastapi.testclient import TestClient

from app import voice
from app.main import app
from test_audio import B, FakeVoice, approve, generate, instruction, reload, verified_plan
from test_review import A, Plan, ready_plan

client = TestClient(app)


@pytest.fixture(autouse=True)
def speaker():
    fake = FakeVoice()
    app.dependency_overrides[voice.get_voice] = lambda: fake
    return fake


def publish(plan, status=200, revision=None, headers=A):
    response = client.post(plan.path + "/publish", headers=headers,
                           json={"expected_revision": revision or plan.revision})
    assert response.status_code == status, response.text
    return response.json()


def patient(plan, status=200, headers=A):
    response = client.get(plan.path + "/patient", headers=headers)
    assert response.status_code == status, response.text
    return response.json()


def record_and_approve(plan, index=0):
    audio = generate(plan, instruction_id=instruction(plan, index)["id"])
    approve(plan, audio["id"])
    return audio


def publishable():
    plan = verified_plan()
    record_and_approve(plan)
    return plan


def refused(plan, field_part):
    error = publish(plan, status=422)["error"]
    assert error["code"] == "REVIEW_REQUIRED"
    assert any(field_part in field for field in error["field_ids"]) or field_part == ""
    return error


def test_publishing_creates_a_version_the_patient_can_open(store):
    plan = publishable()
    assert publish(plan) == {"version_number": 1}
    assert reload(plan)["plan"]["status"] == "published"
    assert reload(plan)["published_version"] == 1
    view = patient(plan)
    assert view["version_number"] == 1 and view["version_id"]
    [med] = view["medications"]
    [item] = med["instructions"]
    assert med["package_photo_url"].startswith("memory://")
    assert item["audio_url"].startswith("memory://") and item["audio_url"].endswith(".mp3")
    assert (item["quantity"], item["unit"], item["time_period"], item["meal_relation"]) == (
        1, "tablet", "morning", "after_food")


def test_patient_view_carries_no_words():
    plan = publishable()
    publish(plan)
    text = json.dumps(patient(plan))
    for private in ("spoken_script", "medicine_name", "FICTIONAL", "source_text", "எடுத்துக்கொள்ளுங்கள்",
                    "review_issues", "source_file", "script_hash"):
        assert private not in text


def test_publishing_twice_gives_one_version(store):
    plan = publishable()
    first, second = publish(plan), publish(plan)
    assert first == second == {"version_number": 1}
    assert store.published_count(plan.body["plan"]["id"]) == 1


def test_each_requirement_blocks_publishing_by_itself(store):
    plan = ready_plan()                       # not approved
    assert publish(plan, status=422)["error"]["code"] == "REVIEW_REQUIRED"
    plan.verify()                             # approved, but nothing recorded
    refused(plan, ".audio")
    audio = generate(plan)                    # recorded, but not listened to
    refused(plan, ".audio")
    approve(plan, audio["id"])
    plan_id = plan.body["plan"]["id"]
    store._audio[audio["id"]].script_hash = "an older sentence"   # recording no longer matches
    refused(plan, ".audio")
    store._audio[audio["id"]].script_hash = generate_hash(store, plan_id)
    assert publish(plan) == {"version_number": 1}


def generate_hash(store, plan_id):
    from app.audio import script_hash
    draft = store.get_plan(plan_id).draft
    item = draft.medications[0].instructions[0]
    return script_hash(item.spoken_script, draft.language, "voice-1/model-1")


def test_incomplete_draft_cannot_slip_through_an_old_approval(store):
    plan = publishable()
    plan_id = plan.body["plan"]["id"]
    row = store.get_plan(plan_id)
    row.draft.medications[0].package_photo_id = None
    store.save_draft(plan_id, plan.revision, row.draft)
    store.set_approved(plan_id, plan.revision + 1)        # approval claimed for the broken draft
    assert publish(plan, status=422, revision=plan.revision + 1)["error"]["code"] == "REVIEW_REQUIRED"
    assert store.published_count(plan_id) == 0


def test_old_version_and_other_account_are_refused():
    plan = publishable()
    assert publish(plan, status=409, revision=plan.revision - 1)["error"]["code"] == "STALE_REVISION"
    assert publish(plan, status=403, headers=B)["error"]["code"] == "FORBIDDEN"


def test_editing_after_publishing_leaves_the_published_version_alone(store):
    plan = publishable()
    publish(plan)
    published = store.latest_published(plan.body["plan"]["id"]).payload
    instruction(plan)["time_period"] = "night"
    plan.save(plan.meds)
    body = reload(plan)
    assert body["plan"]["status"] == "review_required" and body["published_version"] == 1
    assert patient(plan)["version_number"] == 1
    assert patient(plan)["medications"][0]["instructions"][0]["time_period"] == "morning"
    plan.verify()
    record_and_approve(plan)
    assert publish(plan) == {"version_number": 2}
    assert patient(plan)["medications"][0]["instructions"][0]["time_period"] == "night"
    assert store.get_published(plan.body["plan"]["id"], plan.revision - 1).payload == published


def test_nothing_to_show_before_publishing():
    plan = publishable()
    assert patient(plan, status=404)["error"]["code"] == "NOT_FOUND"
    assert client.get("/api/plans/nope/patient", headers=A).status_code == 404
    publish(plan)
    assert patient(plan, status=403, headers=B)["error"]["code"] == "FORBIDDEN"


def test_archiving_closes_the_patient_view_and_publishing():
    plan = publishable()
    publish(plan)
    assert client.post(plan.path + "/archive", headers=B).status_code == 403
    assert client.post(plan.path + "/archive", headers=A).json() == {"archived": True}
    assert client.post(plan.path + "/archive", headers=A).json() == {"archived": True}  # repeating is safe
    assert patient(plan, status=404)["error"]["code"] == "NOT_FOUND"
    assert reload(plan)["archived"] is True
    assert client.get("/api/plans", headers=A).json()[-1]["archived"] is True
    instruction(plan)["time_period"] = "afternoon"
    plan.save(plan.meds)
    plan.verify()
    record_and_approve(plan)
    assert publish(plan, status=422)["error"]["code"] == "INVALID_INPUT"


def test_list_shows_published_state():
    plan = publishable()
    publish(plan)
    [summary] = [s for s in client.get("/api/plans", headers=A).json() if s["id"] == plan.body["plan"]["id"]]
    assert summary["status"] == "published" and summary["published_version"] == 1
    assert summary["archived"] is False


def test_version_history_lists_each_published_snapshot_and_needs_ownership(store):
    plan = publishable()
    assert client.get(plan.path + "/versions", headers=A).json() == []
    publish(plan)
    [version] = client.get(plan.path + "/versions", headers=A).json()
    assert version == {"version_number": 1, "draft_revision": version["draft_revision"],
                       "medicine_count": 1, "instruction_count": 1}
    assert client.get(plan.path + "/versions").status_code == 401
    assert client.get(plan.path + "/versions", headers=B).status_code in (403, 404)
