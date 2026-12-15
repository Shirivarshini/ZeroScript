from fastapi import Depends

from app import models as m
from app.access import owned_plan
from app.fixture_data import load
from app.routes import api_router

router = api_router()


@router.post("/plans/{plan_id}/checks", response_model=m.CheckSession, status_code=201,
             operation_id="start_check", dependencies=[Depends(owned_plan)])
def start_check(plan_id: str):
    return load("check.json")["session"]


@router.post("/checks/{session_id}/answers", response_model=m.AnswerResult, operation_id="answer")
def answer(session_id: str, data: m.Answer):
    return load("check.json")["answers"]["retry"]


@router.get("/plans/{plan_id}/checks", response_model=list[m.SessionResult],
            operation_id="list_results", dependencies=[Depends(owned_plan)])
def list_results(plan_id: str):
    return load("results.json")
