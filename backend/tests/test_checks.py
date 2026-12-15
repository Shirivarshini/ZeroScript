import json

import pytest
from fastapi.testclient import TestClient

from app import checks, rules, voice
from app.main import app
from conftest import image_bytes
from test_audio import B, FakeVoice
from test_review import A, Plan

client = TestClient(app)


class Clock:
    """Each look at the clock moves it on, so separate answers are never mistaken for a double tap."""

    def __init__(self):
        self.step = 10
        self.moment = checks.datetime(2026, 12, 15, 9, 0, 0, tzinfo=checks.timezone.utc)

    def __call__(self):
        self.moment += checks.timedelta(seconds=self.step)
        return self.moment


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    fake = Clock()
    monkeypatch.setattr(checks, "now", fake)
    app.dependency_overrides[voice.get_voice] = lambda: FakeVoice()
    return fake


def instruction(time):
    return {"id": "", "quantity": 1, "unit": "tablet", "time_period": time, "meal_relation": "after_food"}


def published(times=(("morning",), ("night",))):
    """A published plan with one medicine per entry of `times`, each due at those times."""
    plan = Plan()
    plan.save([{"id": "", "medicine_name": f"MEDICINE {n}", "instructions": [instruction(t) for t in when]}
               for n, when in enumerate(times)])
    for med in plan.meds:
        plan.take(client.post(plan.path + "/package-photo", headers=A,
                              files={"file": ("p.png", image_bytes())},
                              data={"expected_revision": str(plan.revision), "medication_id": med["id"]}))
    meds = plan.meds
    for med in meds:
        med["identity_verified"] = True
    plan.save(meds)
    plan.verify()
    for med in plan.meds:
        for item in med["instructions"]:
            audio = client.post(plan.path + "/audio", headers=A, json={
                "expected_revision": plan.revision, "instruction_id": item["id"]}).json()
            client.post(f"/api/audio/{audio['id']}/approve", headers=A, json={"expected_revision": plan.revision})
    assert client.post(plan.path + "/publish", headers=A, json={"expected_revision": plan.revision}).status_code == 200
    plan.med_ids = [m["id"] for m in plan.meds]
    return plan


def start(plan, status=201, headers=A):
    response = client.post(plan.path + "/checks", headers=headers)
    assert response.status_code == status, response.text
    return response.json()


def answer(session, question, choice, status=200, headers=A):
    response = client.post(f"/api/checks/{session['session_id']}/answers", headers=headers,
                           json={"question_id": question["id"], "choice_id": choice})
    assert response.status_code == status, response.text
    return response.json()


def ids(choices):
    return [c["id"] for c in choices]


def results(plan, headers=A):
    return client.get(plan.path + "/checks", headers=headers).json()


def test_two_questions_are_made_from_the_published_plan():
    plan = published()
    session = start(plan)
    package, time = session["questions"]
    assert (package["kind"], time["kind"]) == ("package", "time")
    assert package["prompt_clip"] == "q_package_morning"
    assert set(ids(package["choices"])) == {*plan.med_ids, "decoy"}
    assert all(c["image_url"] for c in package["choices"])
    decoy = next(c for c in package["choices"] if c["id"] == "decoy")
    assert decoy["image_url"] == "/decoy-package.png"
    assert time["prompt_clip"] == "q_time" and time["shown_image_url"].startswith("memory://")
    assert ids(time["choices"]) and set(ids(time["choices"])) == {"morning", "afternoon", "night"}
    assert session["version_id"] == client.get(plan.path + "/patient", headers=A).json()["version_id"]


def test_the_response_never_says_which_answer_is_right():
    text = json.dumps(start(published()))
    assert "correct" not in text and "replay" not in text and "answer" not in text


def test_right_first_time_is_recorded_without_help():
    plan = published()
    session = start(plan)
    package, time = session["questions"]
    first = answer(session, package, plan.med_ids[0])
    assert first == {"outcome": "correct", "attempt": 1, "replay_audio_url": None, "choices": None}
    answer(session, time, "morning")
    [result] = results(plan)
    assert result["version_number"] == 1 and result["completed_at"]
    assert result["questions"] == [
        {"kind": "package", "first_attempt_correct": True, "attempts": 1, "needed_help": False},
        {"kind": "time", "first_attempt_correct": True, "attempts": 1, "needed_help": False}]


def test_wrong_answer_replays_the_instruction_and_rearranges_the_choices():
    plan = published()
    session = start(plan)
    package, _ = session["questions"]
    retry = answer(session, package, "decoy")
    assert retry["outcome"] == "retry" and retry["attempt"] == 1
    assert retry["replay_audio_url"].startswith("memory://") and retry["replay_audio_url"].endswith(".mp3")
    assert sorted(ids(retry["choices"])) == sorted(ids(package["choices"]))
    assert ids(retry["choices"]) != ids(package["choices"])
    assert answer(session, package, plan.med_ids[0])["outcome"] == "correct"
    [result] = results(plan)
    assert result["questions"][0] == {"kind": "package", "first_attempt_correct": False,
                                      "attempts": 2, "needed_help": False}
    assert result["completed_at"] is None  # the time question is still open


def test_replay_is_the_instruction_the_question_was_about(store):
    plan = published()
    session = start(plan)
    package, time = session["questions"]
    first_med_audio = client.get(plan.path + "/patient", headers=A).json()["medications"][0][
        "instructions"][0]["audio_url"]
    assert answer(session, package, "decoy")["replay_audio_url"] == first_med_audio
    assert answer(session, time, "night")["replay_audio_url"] == first_med_audio


def test_two_wrong_answers_ask_for_the_pharmacist_and_close_the_question():
    plan = published()
    session = start(plan)
    package, time = session["questions"]
    answer(session, package, "decoy")
    helped = answer(session, package, "decoy")
    assert helped["outcome"] == "help" and helped["attempt"] == 2 and helped["replay_audio_url"]
    assert answer(session, package, plan.med_ids[0], status=422)["error"]["code"] == "INVALID_INPUT"
    answer(session, time, "morning")
    [result] = results(plan)
    assert result["questions"][0] == {"kind": "package", "first_attempt_correct": False,
                                      "attempts": 2, "needed_help": True}
    assert result["completed_at"]


def test_a_quick_double_tap_counts_once(clock):
    plan = published()
    session = start(plan)
    package, _ = session["questions"]
    clock.step = 0.2
    first = answer(session, package, "decoy")
    again = answer(session, package, "decoy")
    assert first == again and again["attempt"] == 1
    clock.step = 10
    assert answer(session, package, "decoy")["outcome"] == "help"   # a real second try
    assert results(plan)[0]["questions"][0]["attempts"] == 2


def test_bad_questions_and_choices_are_refused():
    plan = published()
    session = start(plan)
    package, _ = session["questions"]
    assert answer(session, {"id": "nope"}, "decoy", status=404)["error"]["code"] == "NOT_FOUND"
    assert answer(session, package, "morning", status=422)["error"]["code"] == "INVALID_INPUT"
    bogus = {**session, "session_id": "nope"}
    assert answer(bogus, package, "decoy", status=404)["error"]["code"] == "NOT_FOUND"
    assert results(plan)[0]["questions"][0]["attempts"] == 0


def test_a_new_version_ends_the_old_session_and_starts_a_new_one():
    plan = published()
    old = start(plan)
    meds = plan.meds
    meds[0]["instructions"][0]["time_period"] = "afternoon"
    plan.save(meds)
    plan.verify()
    for med in plan.meds:
        for item in med["instructions"]:
            audio = client.post(plan.path + "/audio", headers=A, json={
                "expected_revision": plan.revision, "instruction_id": item["id"]}).json()
            client.post(f"/api/audio/{audio['id']}/approve", headers=A, json={"expected_revision": plan.revision})
    assert client.post(plan.path + "/publish", headers=A, json={"expected_revision": plan.revision}).json() == {
        "version_number": 2}
    assert answer(old, old["questions"][0], "decoy", status=409)["error"]["code"] == "STALE_VERSION"
    new = start(plan)
    assert new["session_id"] != old["session_id"] and new["version_id"] != old["version_id"]
    assert new["questions"][0]["prompt_clip"] == "q_package_afternoon"
    assert [r["version_number"] for r in results(plan)] == [1, 2]
    assert results(plan)[0]["questions"][0]["attempts"] == 0     # the old session stays as it was


def test_nothing_can_start_before_publishing_or_after_archiving():
    plan = Plan()
    assert start(plan, status=404)["error"]["code"] == "NOT_FOUND"
    ready = published()
    session = start(ready)
    client.post(ready.path + "/archive", headers=A)
    assert start(ready, status=404)["error"]["code"] == "NOT_FOUND"
    assert answer(session, session["questions"][0], "decoy", status=404)["error"]["code"] == "NOT_FOUND"
    assert len(results(ready)) == 1       # the pharmacist can still read what was recorded


def test_another_account_can_neither_start_answer_nor_read():
    plan = published()
    session = start(plan)
    assert start(plan, status=403, headers=B)["error"]["code"] == "FORBIDDEN"
    assert answer(session, session["questions"][0], "decoy", status=403, headers=B)["error"]["code"] == "FORBIDDEN"
    assert client.get(plan.path + "/checks", headers=B).status_code == 403


def test_a_single_medicine_still_has_a_wrong_choice():
    session = start(published(times=(("morning",),)))
    assert "decoy" in ids(session["questions"][0]["choices"])
    assert len(session["questions"][0]["choices"]) == 2


def test_a_medicine_due_twice_is_right_at_either_time():
    plan = published(times=(("morning", "night"), ("afternoon",)))
    session = start(plan)
    _, time = session["questions"]
    assert answer(session, time, "night")["outcome"] == "correct"


# The rules, without a server.

def test_the_asked_time_prefers_a_time_with_one_medicine():
    assert rules.package_question([("a", {"morning"}), ("b", {"night"})]) == ("morning", {"a"})
    assert rules.package_question([("a", {"morning"}), ("b", {"morning", "night"})]) == ("night", {"b"})


def test_when_every_time_is_shared_either_medicine_is_right():
    assert rules.package_question([("a", {"night"}), ("b", {"night"})]) == ("night", {"a", "b"})


@pytest.mark.parametrize("attempt,correct,expected", [
    (1, True, "correct"), (2, True, "correct"), (1, False, "retry"), (2, False, "help")])
def test_outcomes(attempt, correct, expected):
    assert rules.outcome(attempt, correct) == expected
