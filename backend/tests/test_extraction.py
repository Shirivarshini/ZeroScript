import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import httpx2
import pytest
from fastapi.testclient import TestClient
from google.genai import errors

from app import extraction
from app.extraction import GeminiExtractor, Extraction, gemini_client
from app.main import app
from conftest import image_bytes

A = {"Authorization": "Bearer test-token"}
client = TestClient(app)


def medicine(name="FICTIONAL MEDICINE A", **changes):
    instruction = {"quantity": 1, "unit": "tablet", "time_period": "morning",
                   "meal_relation": "after_food"}
    return {"source_text": name + ": one tablet in the morning after food.", "medicine_name": name,
            "duration_text": None, "review_issues": [], "instructions": [instruction], **changes}


def reply(*medicines):
    return json.dumps({"medications": list(medicines)})


class FakeGemini:
    """Stands in for the Gemini client: each call takes the next scripted outcome."""

    def __init__(self, *outcomes, before=None):
        self.outcomes = list(outcomes)
        self.before = before
        self.calls = []
        self.models = self

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.before:
            self.before()
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(text=outcome)


def use(fake, model="test-model"):
    extractor = GeminiExtractor(fake, model)
    app.dependency_overrides[extraction.get_extractor] = lambda: extractor


def new_plan():
    plan = client.post("/api/plans", headers=A, json={"reference_code": "E"}).json()["plan"]
    path = f"/api/plans/{plan['id']}"
    client.post(path + "/source", headers=A, files={"file": ("x.png", image_bytes())},
                data={"expected_revision": "1"})
    return path


def extract(path, revision=2):
    return client.post(path + "/extract", headers=A, json={"expected_revision": revision})


def assert_refused(response, path, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code
    plan = client.get(path, headers=A).json()["plan"]
    assert plan["medications"] == [] and plan["draft_revision"] == 2  # draft untouched


def api_error(status):
    cls = errors.ClientError if status < 500 else errors.ServerError
    return cls(status, {"error": {"message": "nope"}})


def test_result_becomes_an_editable_draft_with_server_ids():
    second = medicine("FICTIONAL MEDICINE B", instructions=[
        {"quantity": 1, "unit": "capsule", "time_period": "night", "meal_relation": "unspecified"}])
    fake = FakeGemini(reply(medicine(), second))
    use(fake)
    path = new_plan()
    response = extract(path)
    assert response.status_code == 200, response.text
    body = response.json()
    first, other = body["plan"]["medications"]
    assert body["plan"]["draft_revision"] == 3
    assert body["plan"]["status"] == "review_required"
    assert first["medicine_name"] == "FICTIONAL MEDICINE A"
    assert first["source_text"].startswith("FICTIONAL MEDICINE A")
    assert first["identity_verified"] is False and first["package_photo_id"] is None
    assert first["instructions"][0]["spoken_script"].startswith("காலையில்")
    assert len({first["id"], other["id"], first["instructions"][0]["id"],
                other["instructions"][0]["id"]}) == 4
    assert {"PHOTO_MISSING", "IDENTITY_REVIEW_REQUIRED"} <= {i["code"] for i in body["blocking_issues"]}
    assert client.get(path, headers=A).json()["plan"] == body["plan"]  # saved


def test_unsupported_quantity_is_left_blank_and_flagged():
    odd = medicine(instructions=[{"quantity": 3, "unit": "tablet", "time_period": "morning",
                                  "meal_relation": "needs_review"}])
    use(FakeGemini(reply(odd)))
    body = extract(new_plan()).json()
    med = body["plan"]["medications"][0]
    assert med["instructions"][0]["quantity"] is None
    assert med["review_issues"] == ["UNSUPPORTED_SCHEDULE"]
    assert "UNSUPPORTED_SCHEDULE" in {i["code"] for i in body["blocking_issues"]}


@pytest.mark.parametrize("answer", [reply(), reply(*[medicine()] * 4)], ids=["none", "four"])
def test_unusable_medicine_count_is_refused_not_trimmed(answer):
    use(FakeGemini(answer))
    path = new_plan()
    assert_refused(extract(path), path, 422, "INVALID_INPUT")


def test_needs_a_prescription_image():
    use(FakeGemini())
    plan = client.post("/api/plans", headers=A, json={"reference_code": "E"}).json()["plan"]
    response = extract(f"/api/plans/{plan['id']}", revision=1)
    assert response.json()["error"]["code"] == "INVALID_INPUT"


def test_quota_is_reported_and_not_retried():
    fake = FakeGemini(api_error(429))
    use(fake)
    path = new_plan()
    assert_refused(extract(path), path, 429, "RATE_LIMITED")
    assert len(fake.calls) == 1


@pytest.mark.parametrize("failure", [api_error(503), httpx2.ReadTimeout("slow"), "{not json",
                                     '{"medications": [{"medicine_name": "x"}]}'],
                         ids=["server-error", "timeout", "bad-json", "wrong-shape"])
def test_passing_failure_is_retried_once(failure):
    fake = FakeGemini(failure, reply(medicine()))
    use(fake)
    assert extract(new_plan()).status_code == 200
    assert len(fake.calls) == 2


@pytest.mark.parametrize("failure", [api_error(503), httpx2.ReadTimeout("slow"), "{not json"],
                         ids=["server-error", "timeout", "bad-json"])
def test_repeated_failure_leaves_the_draft_alone(failure):
    use(FakeGemini(failure, failure))
    path = new_plan()
    assert_refused(extract(path), path, 503, "PROVIDER_UNAVAILABLE")


def test_rejected_key_or_model_is_not_retried():
    fake = FakeGemini(api_error(403))
    use(fake)
    path = new_plan()
    assert_refused(extract(path), path, 503, "PROVIDER_UNAVAILABLE")
    assert len(fake.calls) == 1


def test_edit_made_while_gemini_was_reading_wins(store):
    path = new_plan()
    plan_id = path.rsplit("/", 1)[1]

    def pharmacist_saves():
        row = store.get_plan(plan_id)
        row.draft.review_issues = ["EDITED"]
        store.save_draft(plan_id, 2, row.draft)

    use(FakeGemini(reply(medicine()), before=pharmacist_saves))
    response = extract(path)
    assert response.status_code == 409
    assert store.get_plan(plan_id).draft.review_issues == ["EDITED"]
    assert store.get_plan(plan_id).draft.medications == []


def test_same_image_and_model_is_read_once():
    fake = FakeGemini(reply(medicine()))
    use(fake)
    first, second = new_plan(), new_plan()
    assert extract(first).status_code == 200
    assert extract(second).status_code == 200
    assert len(fake.calls) == 1


def test_not_configured_says_so_and_changes_nothing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    del app.dependency_overrides[extraction.get_extractor]
    extraction.get_extractor.cache_clear()
    path = new_plan()
    assert_refused(extract(path), path, 503, "PROVIDER_UNAVAILABLE")
    extraction.get_extractor.cache_clear()


def test_real_library_sends_the_image_and_schema():
    seen = {}

    class Gemini(BaseHTTPRequestHandler):
        def do_POST(self):
            seen["path"] = self.path
            seen["body"] = json.loads(self.rfile.read(int(self.headers["content-length"])))
            payload = json.dumps({"candidates": [{"content": {
                "role": "model", "parts": [{"text": reply(medicine())}]}}]}).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Gemini)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        real = gemini_client("test-key", base_url=f"http://127.0.0.1:{server.server_port}")
        result = GeminiExtractor(real, "test-model").extract(image_bytes(), "image/png")
    finally:
        server.shutdown()
        server.server_close()
    assert isinstance(result, Extraction) and len(result.medications) == 1
    assert seen["path"].endswith("models/test-model:generateContent")
    parts = seen["body"]["contents"][0]["parts"]
    sent = next(p["inlineData"] for p in parts if "inlineData" in p)
    assert sent["mime_type"] == "image/png"  # the library's spelling; the API accepts it
    assert base64.urlsafe_b64decode(sent["data"] + "==") == image_bytes()
    config = seen["body"]["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert "medications" in json.dumps(config)
    assert '"default"' not in json.dumps(config)  # the API refuses defaults in a schema
