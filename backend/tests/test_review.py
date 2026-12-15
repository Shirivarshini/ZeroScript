import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scripts_ta import build_script
from conftest import image_bytes

A = {"Authorization": "Bearer test-token"}
client = TestClient(app)


def instruction(**changes):
    return {"id": "", "quantity": 1, "unit": "tablet", "time_period": "morning",
            "meal_relation": "after_food", "spoken_script": None, **changes}


def medicine(**changes):
    return {"id": "", "medicine_name": "FICTIONAL A", "instructions": [instruction()], **changes}


class Plan:
    def __init__(self):
        body = client.post("/api/plans", headers=A, json={"reference_code": "R"}).json()
        self.path = f"/api/plans/{body['plan']['id']}"
        self.body = body

    @property
    def revision(self):
        return self.body["plan"]["draft_revision"]

    @property
    def meds(self):
        return self.body["plan"]["medications"]

    def take(self, response, status=200):
        assert response.status_code == status, response.text
        if status == 200:
            self.body = response.json()
        return response.json()

    def save(self, medications, status=200, revision=None):
        return self.take(client.patch(self.path, headers=A, json={
            "expected_revision": revision or self.revision, "medications": medications}), status)

    def photo(self, medication_id):
        return self.take(client.post(
            self.path + "/package-photo", headers=A, files={"file": ("p.png", image_bytes())},
            data={"expected_revision": str(self.revision), "medication_id": medication_id}))

    def verify(self, status=200, revision=None):
        return self.take(client.post(self.path + "/verify", headers=A, json={
            "expected_revision": revision or self.revision}), status)


def ready_plan():
    plan = Plan()
    plan.save([medicine()])
    plan.photo(plan.meds[0]["id"])
    plan.meds[0]["identity_verified"] = True
    plan.save(plan.meds)
    return plan


def codes(plan):
    return {issue["code"] for issue in plan.body["blocking_issues"]}


def test_every_complete_instruction_has_a_tamil_sentence():
    seen = set()
    for quantity in (1, 2):
        for unit in ("tablet", "capsule"):
            for time in ("morning", "afternoon", "night"):
                for meal in ("before_food", "with_food", "after_food", "unspecified"):
                    script = build_script(quantity, unit, time, meal)
                    assert script.endswith("எடுத்துக்கொள்ளுங்கள்.") and "  " not in script
                    seen.add(script)
    assert len(seen) == 48


@pytest.mark.parametrize("values", [
    (None, "tablet", "morning", "after_food"), (1, None, "morning", "after_food"),
    (1, "tablet", None, "after_food"), (1, "tablet", "morning", "needs_review")])
def test_incomplete_instruction_has_no_sentence(values):
    assert build_script(*values) is None


def test_manual_entry_gets_ids_and_a_script():
    plan = Plan()
    plan.save([medicine()])
    med = plan.meds[0]
    assert plan.revision == 2 and med["id"] and med["instructions"][0]["id"]
    assert med["instructions"][0]["spoken_script"] == build_script(1, "tablet", "morning", "after_food")


def test_existing_ids_survive_and_unknown_or_repeated_ids_are_refused():
    plan = Plan()
    plan.save([medicine()])
    ids = plan.meds[0]["id"], plan.meds[0]["instructions"][0]["id"]
    plan.save(plan.meds)
    assert (plan.meds[0]["id"], plan.meds[0]["instructions"][0]["id"]) == ids
    for bad in ([medicine(id="made-up")], [plan.meds[0], plan.meds[0]],
                [medicine(instructions=[instruction(id=ids[1])])]):
        assert plan.save(bad, status=422)["error"]["code"] == "INVALID_INPUT"


def test_changed_fields_replace_the_old_script():
    plan = Plan()
    plan.save([medicine()])
    plan.meds[0]["instructions"][0]["time_period"] = "night"
    plan.save(plan.meds)
    assert plan.meds[0]["instructions"][0]["spoken_script"] == build_script(1, "tablet", "night", "after_food")


def test_pharmacists_own_wording_is_kept():
    plan = Plan()
    plan.save([medicine()])
    plan.meds[0]["instructions"][0]["spoken_script"] = "  என் சொற்கள்.  "
    plan.save(plan.meds)
    plan.save(plan.meds)
    assert plan.meds[0]["instructions"][0]["spoken_script"] == "என் சொற்கள்."
    plan.meds[0]["instructions"][0].update(quantity=2, spoken_script="புதிய சொற்கள்.")
    plan.save(plan.meds)
    assert plan.meds[0]["instructions"][0]["spoken_script"] == "புதிய சொற்கள்."


def test_script_is_removed_when_a_field_becomes_unknown():
    plan = Plan()
    plan.save([medicine()])
    plan.meds[0]["instructions"][0]["meal_relation"] = "needs_review"
    plan.save(plan.meds)
    assert plan.meds[0]["instructions"][0]["spoken_script"] is None
    assert {"MEAL_REVIEW_REQUIRED", "SPOKEN_SCRIPT_MISSING"} <= codes(plan)


def test_photo_and_source_wording_belong_to_the_server():
    plan = Plan()
    plan.save([medicine(source_text="as first read", package_photo_id="someone-elses-asset",
                        identity_verified=True)])
    assert plan.meds[0]["package_photo_id"] is None
    assert plan.meds[0]["identity_verified"] is False  # nothing to compare without a photo
    plan.photo(plan.meds[0]["id"])
    photo = plan.meds[0]["package_photo_id"]
    plan.meds[0].update(package_photo_id=None, source_text="rewritten")
    plan.save(plan.meds)
    assert plan.meds[0]["package_photo_id"] == photo
    assert plan.meds[0]["source_text"] == "as first read"


def test_renaming_a_medicine_means_confirming_it_again():
    plan = ready_plan()
    plan.meds[0]["medicine_name"] = "FICTIONAL B"
    plan.save(plan.meds)
    assert plan.meds[0]["identity_verified"] is False
    plan.meds[0]["identity_verified"] = True
    plan.save(plan.meds)
    assert plan.meds[0]["identity_verified"] is True


def test_pharmacist_clears_a_sticky_flag_by_sending_it_removed():
    plan = Plan()
    plan.save([medicine(review_issues=["UNCLEAR_SOURCE"])])
    assert "UNCLEAR_SOURCE" in codes(plan)
    plan.meds[0]["review_issues"] = []
    plan.save(plan.meds)
    assert "UNCLEAR_SOURCE" not in codes(plan)


def test_stale_save_and_stale_approval_are_refused():
    plan = ready_plan()
    old = plan.revision - 1
    assert plan.save(plan.meds, status=409, revision=old)["error"]["code"] == "STALE_REVISION"
    assert plan.verify(status=409, revision=old)["error"]["code"] == "STALE_REVISION"


def test_incomplete_plan_cannot_be_verified():
    plan = Plan()
    plan.save([medicine()])
    error = plan.verify(status=422)["error"]
    assert error["code"] == "REVIEW_REQUIRED"
    assert any(field.endswith(".package_photo_id") for field in error["field_ids"])
    assert client.get(plan.path, headers=A).json()["plan"]["status"] == "review_required"


def test_complete_plan_is_verified_and_any_edit_undoes_it(store):
    plan = ready_plan()
    revision = plan.revision
    plan.verify()
    assert plan.body["plan"]["status"] == "verified" and plan.revision == revision
    assert store.verifications == [(plan.body["plan"]["id"], revision, "user-a")]
    assert client.get("/api/plans", headers=A).json()[-1]["status"] == "verified"
    plan.save(plan.meds)
    assert plan.body["plan"]["status"] == "review_required"
    plan.verify()
    plan.photo(plan.meds[0]["id"])
    assert plan.body["plan"]["status"] == "review_required"
