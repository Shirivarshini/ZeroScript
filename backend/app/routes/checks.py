from fastapi import Depends

from app import checks
from app import models as m
from app.access import owned_plan
from app.auth import require_user
from app.deps import get_store
from app.errors import ApiError
from app.routes import api_router
from app.store import PlanRow, Store

router = api_router()


def _open_version(row: PlanRow, store: Store):
    latest = None if row.archived else store.latest_published(row.id)
    if latest is None:
        raise ApiError(404, "NOT_FOUND", "Nothing is published for this plan.")
    return latest


@router.post("/plans/{plan_id}/checks", response_model=m.CheckSession, status_code=201,
             operation_id="start_check")
def start_check(row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    latest = _open_version(row, store)
    check = store.create_check(row.id, latest.id, checks.build_questions(latest.payload))
    return checks.session_view(check, store)


@router.post("/checks/{session_id}/answers", response_model=m.AnswerResult, operation_id="answer")
def answer(session_id: str, data: m.Answer, user_id: str = Depends(require_user),
           store: Store = Depends(get_store)):
    check = store.get_check(session_id)
    if check is None:
        raise ApiError(404, "NOT_FOUND", "Session not found.")
    row = owned_plan(check.plan_id, user_id, store)
    latest = _open_version(row, store)
    if latest.id != check.version_id:
        raise ApiError(409, "STALE_VERSION", "The plan has a newer version. Start again.")
    question = next((q for q in check.questions if q["id"] == data.question_id), None)
    if question is None:
        raise ApiError(404, "NOT_FOUND", "Question not found.", field_ids=["question_id"])
    result, attempts, completed_at = checks.answer_question(check, question, data.choice_id, store)
    if attempts is not None:
        store.save_check(check.id, attempts, completed_at)
    return result


@router.get("/plans/{plan_id}/checks", response_model=list[m.SessionResult],
            operation_id="list_results")
def list_results(row: PlanRow = Depends(owned_plan), store: Store = Depends(get_store)):
    numbers = {v.id: v.version_number for v in store.list_published(row.id)}
    return [checks.session_result(check, numbers[check.version_id])
            for check in store.list_checks(row.id)]
