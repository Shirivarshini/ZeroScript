import json
from pathlib import Path

from fastapi.testclient import TestClient

from app import models
from app.export_openapi import render
from app.main import app
from conftest import image_bytes

ROOT = Path(__file__).resolve().parents[2]
AUTH = {"Authorization": "Bearer test-token"}
client = TestClient(app)

PNG = ("x.png", image_bytes(), "image/png")
MEDS = [{"id": "", "medicine_name": "FICTIONAL"}]

# method, path, request kwargs, expected status
ROUTES = [
    ("GET", "/api/plans", {}, 200),
    ("POST", "/api/plans", {"json": {"reference_code": "DEMO-001"}}, 201),
    ("GET", "/api/plans/demo-plan-001", {}, 200),
    ("POST", "/api/plans/demo-plan-001/source",
     {"files": {"file": PNG}, "data": {"expected_revision": "1"}}, 200),
    ("POST", "/api/plans/demo-plan-001/package-photo",
     {"files": {"file": PNG}, "data": {"expected_revision": "2", "medication_id": "demo-med-a"}}, 200),
    ("POST", "/api/plans/demo-plan-001/extract", {"json": {"expected_revision": 3}}, 200),
    ("PATCH", "/api/plans/demo-plan-001", {"json": {"expected_revision": 4, "medications": MEDS}}, 200),
    # No photo or confirmed identity yet, so approval is refused.
    ("POST", "/api/plans/demo-plan-001/verify", {"json": {"expected_revision": 5}}, 422),
    ("POST", "/api/plans/demo-plan-001/audio",
     {"json": {"expected_revision": 5, "instruction_id": "demo-instruction-a"}}, 422),
    ("POST", "/api/audio/demo-audio-a/approve", {"json": {"expected_revision": 5}}, 404),
    ("POST", "/api/plans/demo-plan-001/publish", {"json": {"expected_revision": 5}}, 422),  # not approved
    ("GET", "/api/plans/demo-plan-001/patient", {}, 404),  # nothing published
    ("POST", "/api/plans/demo-plan-001/checks", {}, 404),  # nothing published
    ("POST", "/api/checks/demo-session-1/answers", {"json": {"question_id": "q1", "choice_id": "decoy"}}, 404),
    ("GET", "/api/plans/demo-plan-001/checks", {}, 200),
    ("GET", "/api/plans/demo-plan-001/versions", {}, 200),
    ("POST", "/api/plans/demo-plan-001/archive", {}, 200),
]


def fixture(name):
    return json.loads((ROOT / "fixtures" / name).read_text(encoding="utf-8"))


def assert_error(response, status, code):
    assert response.status_code == status
    error = response.json()["error"]
    assert set(error) == {"code", "message", "field_ids", "retryable"}
    assert error["code"] == code


def test_health_needs_no_token():
    assert client.get("/health").json() == {"ok": True}


def test_every_route_answers_with_fixture_data():
    for method, path, kwargs, status in ROUTES:
        response = client.request(method, path, headers=AUTH, **kwargs)
        assert response.status_code == status, f"{method} {path}: {response.text}"


def test_every_api_route_requires_a_token():
    for method, path, kwargs, _ in ROUTES:
        assert_error(client.request(method, path, **kwargs), 401, "AUTH_REQUIRED")


def test_route_table_is_complete():
    declared = {(m.upper(), p) for p, ops in app.openapi()["paths"].items() for m in ops}
    assert len(declared) == len(ROUTES) + 1  # plus /health


def test_bad_body_uses_the_error_shape():
    response = client.post("/api/plans", headers=AUTH, json={})
    assert_error(response, 422, "INVALID_INPUT")
    assert response.json()["error"]["field_ids"] == ["reference_code"]


def test_unknown_route_uses_the_error_shape():
    assert_error(client.get("/api/nothing", headers=AUTH), 404, "NOT_FOUND")


def test_cors_allows_the_local_website_only():
    def preflight(origin):
        return client.options("/api/plans", headers={
            "Origin": origin, "Access-Control-Request-Method": "GET"})

    allowed = preflight("http://localhost:5173")
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in preflight("https://example.com").headers


def test_fixtures_match_the_models():
    models.PlanDraft.model_validate(fixture("plan_draft.json"))
    models.PlanResponse.model_validate(fixture("plan_response.json"))
    models.PatientView.model_validate(fixture("patient_view.json"))
    check = fixture("check.json")
    models.CheckSession.model_validate(check["session"])
    for answer in check["answers"].values():
        models.AnswerResult.model_validate(answer)
    for summary in fixture("plans.json"):
        models.PlanSummary.model_validate(summary)
    for result in fixture("results.json"):
        models.SessionResult.model_validate(result)


def test_committed_openapi_is_current():
    committed = (ROOT / "contracts" / "openapi.json").read_text(encoding="utf-8")
    assert committed == render()


def test_unexpected_crash_uses_the_error_shape_and_is_logged(store, monkeypatch, caplog):
    def crash(owner_id):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(store, "list_plans", crash)
    response = TestClient(app, raise_server_exceptions=False).get(
        "/api/plans", headers={**AUTH, "Origin": "http://localhost:5173"})
    assert_error(response, 500, "INTERNAL_ERROR")
    assert "secret internal detail" not in response.text
    # Without this header the website cannot read the error at all.
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "secret internal detail" in caplog.text
