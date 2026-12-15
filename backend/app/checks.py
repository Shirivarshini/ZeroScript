"""Show Me: two picture questions about a published plan, and what the patient answered."""
import random
from datetime import datetime, timedelta, timezone

from app import models as m
from app.errors import ApiError
from app.rules import outcome, package_question
from app.store import CheckRow, Store, new_id

rng = random.Random()
DUPLICATE_SECONDS = 1.5   # a second tap this soon on the same picture is the same answer
DECOY = "decoy"
DECOY_IMAGE = "/decoy-package.png"
TIMES = ("morning", "afternoon", "night")


def now() -> datetime:
    return datetime.now(timezone.utc)


def build_questions(payload: dict) -> list[dict]:
    """Questions for one published version. `correct` and `replay_path` stay on the server."""
    meds = payload["medications"]
    times = {med["id"]: {i["time_period"] for i in med["instructions"]} for med in meds}

    asked, right = package_question([(med["id"], times[med["id"]]) for med in meds])
    answer_med = next(med for med in meds if med["id"] in right)
    replay = next(i for i in answer_med["instructions"] if i["time_period"] == asked)["audio_path"]
    package_choices = [{"id": med["id"], "photo_id": med["package_photo_id"]} for med in meds]
    package_choices.append({"id": DECOY, "photo_id": None})
    order = [c["id"] for c in package_choices]
    rng.shuffle(order)
    package = {"id": new_id(), "kind": "package", "prompt_clip": f"q_package_{asked}",
               "shown_photo_id": None, "choices": package_choices, "order": order,
               "correct": sorted(right), "replay_path": replay}

    shown = meds[0]
    time_choices = [{"id": t, "time_period": t} for t in TIMES]
    order = list(TIMES)
    rng.shuffle(order)
    time = {"id": new_id(), "kind": "time", "prompt_clip": "q_time",
            "shown_photo_id": shown["package_photo_id"], "choices": time_choices, "order": order,
            "correct": sorted(times[shown["id"]]), "replay_path": shown["instructions"][0]["audio_path"]}
    return [package, time]


def _arranged(question: dict, wrong: int, store: Store) -> list[m.Choice]:
    """The choices in order. Each wrong answer turns the order round by one place."""
    ids = question["order"]
    turn = wrong % len(ids)
    by_id = {c["id"]: c for c in question["choices"]}
    shown = []
    for choice_id in ids[turn:] + ids[:turn]:
        choice = by_id[choice_id]
        if question["kind"] == "time":
            shown.append(m.Choice(id=choice_id, time_period=choice["time_period"]))
        else:
            url = DECOY_IMAGE if choice_id == DECOY else store.signed_url(choice["photo_id"])
            shown.append(m.Choice(id=choice_id, image_url=url))
    return shown


def session_view(check: CheckRow, store: Store) -> m.CheckSession:
    questions = [m.Question(
        id=q["id"], kind=q["kind"], prompt_clip=q["prompt_clip"],
        shown_image_url=store.signed_url(q["shown_photo_id"]) if q["shown_photo_id"] else None,
        choices=_arranged(q, 0, store)) for q in check.questions]
    return m.CheckSession(session_id=check.id, version_id=check.version_id, questions=questions)


def _result(question: dict, record: dict, store: Store) -> m.AnswerResult:
    kind = record["outcome"]
    return m.AnswerResult(
        outcome=kind, attempt=record["attempt"],
        replay_audio_url=store.audio_url(question["replay_path"]) if kind != "correct" else None,
        choices=_arranged(question, record["attempt"], store) if kind == "retry" else None)


def answer_question(check: CheckRow, question: dict, choice_id: str, store: Store):
    """Returns the result and the attempts to save (None when there is nothing new to save)."""
    if choice_id not in [c["id"] for c in question["choices"]]:
        raise ApiError(422, "INVALID_INPUT", "That picture is not one of the choices.",
                       field_ids=["choice_id"])
    mine = [a for a in check.attempts if a["question_id"] == question["id"]]
    moment = now()
    if mine and mine[-1]["choice_id"] == choice_id:
        age = moment - datetime.fromisoformat(mine[-1]["at"])
        if age < timedelta(seconds=DUPLICATE_SECONDS):
            return _result(question, mine[-1], store), None, check.completed_at
    if mine and mine[-1]["outcome"] != "retry":
        raise ApiError(422, "INVALID_INPUT", "This question has been answered already.")

    number = len(mine) + 1
    record = {"question_id": question["id"], "choice_id": choice_id, "attempt": number,
              "outcome": outcome(number, choice_id in question["correct"]), "at": moment.isoformat()}
    attempts = [*check.attempts, record]
    finished = {a["question_id"] for a in attempts if a["outcome"] != "retry"}
    complete = all(q["id"] in finished for q in check.questions)
    return _result(question, record, store), attempts, moment.isoformat() if complete else None


def session_result(check: CheckRow, version_number: int) -> m.SessionResult:
    questions = []
    for q in check.questions:
        mine = [a for a in check.attempts if a["question_id"] == q["id"]]
        questions.append(m.QuestionResult(
            kind=q["kind"], first_attempt_correct=bool(mine) and mine[0]["outcome"] == "correct",
            attempts=len(mine), needed_help=any(a["outcome"] == "help" for a in mine)))
    return m.SessionResult(session_id=check.id, version_number=version_number,
                           started_at=check.started_at, completed_at=check.completed_at,
                           questions=questions)
