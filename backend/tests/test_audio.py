import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from app import voice
from app.errors import ApiError
from app.main import app
from app.voice import ElevenLabsVoice
from test_review import A, ready_plan

B = {"Authorization": "Bearer other-token"}
MP3 = b"ID3fake-mp3-bytes"
client = TestClient(app)


class FakeVoice:
    provider = "elevenlabs"

    def __init__(self, config="voice-1/model-1", failure=None, before=None):
        self.config, self.failure, self.before = config, failure, before
        self.spoken = []

    def synthesize(self, text):
        self.spoken.append(text)
        if self.before:
            self.before()
        if self.failure:
            raise self.failure
        return MP3


@pytest.fixture
def speaker():
    fake = FakeVoice()
    app.dependency_overrides[voice.get_voice] = lambda: fake
    return fake


def verified_plan():
    plan = ready_plan()
    plan.verify()
    return plan


def instruction(plan, index=0):
    return plan.meds[index]["instructions"][0]


def generate(plan, status=200, revision=None, headers=A, instruction_id=None):
    response = client.post(plan.path + "/audio", headers=headers, json={
        "expected_revision": revision or plan.revision,
        "instruction_id": instruction_id or instruction(plan)["id"]})
    assert response.status_code == status, response.text
    return response.json()


def approve(plan, audio_id, status=200, revision=None, headers=A):
    response = client.post(f"/api/audio/{audio_id}/approve", headers=headers,
                           json={"expected_revision": revision or plan.revision})
    assert response.status_code == status, response.text
    return response.json()


def reload(plan):
    plan.body = client.get(plan.path, headers=A).json()
    return plan.body


def test_audio_speaks_the_approved_sentence_and_waits_for_listening(speaker):
    plan = verified_plan()
    audio = generate(plan)
    assert speaker.spoken == [instruction(plan)["spoken_script"]]
    assert audio["status"] == "generated" and audio["provider"] == "elevenlabs"
    assert audio["url"].startswith("memory://") and audio["url"].endswith(".mp3")
    body = reload(plan)
    assert body["plan"]["status"] == "audio_pending"
    assert [a["id"] for a in body["audio"]] == [audio["id"]]


def test_approving_every_recording_makes_the_plan_ready(speaker):
    plan = verified_plan()
    audio = generate(plan)
    assert approve(plan, audio["id"])["status"] == "approved"
    assert reload(plan)["plan"]["status"] == "ready_to_publish"
    assert client.get("/api/plans", headers=A).json()[-1]["status"] == "ready_to_publish"


def test_asking_again_reuses_the_recording_and_keeps_its_approval(speaker):
    plan = verified_plan()
    first = generate(plan)
    approve(plan, first["id"])
    again = generate(plan)
    assert again["id"] == first["id"] and again["status"] == "approved"
    assert len(speaker.spoken) == 1


def test_after_an_edit_the_same_words_are_reused_but_need_listening_again(speaker):
    plan = verified_plan()
    first = generate(plan)
    approve(plan, first["id"])
    plan.save(plan.meds)  # approval of the plan and of the audio no longer applies
    assert reload(plan)["audio"] == []
    plan.verify()
    again = generate(plan)
    assert again["id"] == first["id"] and again["status"] == "generated"
    assert again["draft_revision"] == plan.revision and len(speaker.spoken) == 1


def test_changed_words_are_recorded_again_and_old_audio_cannot_be_approved(speaker):
    plan = verified_plan()
    old = generate(plan)
    instruction(plan)["time_period"] = "night"
    plan.save(plan.meds)
    plan.verify()
    assert approve(plan, old["id"], status=409)["error"]["code"] == "STALE_REVISION"
    new = generate(plan)
    assert new["id"] != old["id"] and len(speaker.spoken) == 2


def test_audio_needs_an_approved_current_plan(speaker):
    plan = ready_plan()
    assert generate(plan, status=422)["error"]["code"] == "REVIEW_REQUIRED"
    plan.verify()
    generate(plan, status=409, revision=plan.revision - 1)
    assert generate(plan, status=404, instruction_id="nope")["error"]["code"] == "NOT_FOUND"
    assert speaker.spoken == []


def test_other_account_can_neither_record_nor_approve(speaker):
    plan = verified_plan()
    audio = generate(plan)
    assert generate(plan, status=403, headers=B)["error"]["code"] == "FORBIDDEN"
    assert approve(plan, audio["id"], status=403, headers=B)["error"]["code"] == "FORBIDDEN"
    assert approve(plan, "nope", status=404)["error"]["code"] == "NOT_FOUND"


def test_voice_failure_changes_nothing(speaker):
    plan = verified_plan()
    speaker.failure = ApiError(503, "PROVIDER_UNAVAILABLE", "down", retryable=True)
    generate(plan, status=503)
    body = reload(plan)
    assert body["audio"] == [] and body["plan"]["status"] == "verified"


def test_edit_made_during_recording_wins_and_the_paid_audio_is_kept(speaker, store):
    plan = verified_plan()
    revision, plan_id = plan.revision, plan.body["plan"]["id"]
    speaker.before = lambda: store.save_draft(plan_id, revision, store.get_plan(plan_id).draft)
    assert generate(plan, status=409)["error"]["code"] == "STALE_REVISION"
    speaker.before = None
    reload(plan)
    assert plan.body["audio"] == []
    plan.verify()
    generate(plan)
    assert len(speaker.spoken) == 1


def test_another_voice_records_again(speaker):
    plan = verified_plan()
    first = generate(plan)
    speaker.config = "voice-2/model-1"
    assert generate(plan)["id"] != first["id"] and len(speaker.spoken) == 2


def test_not_configured_says_so(monkeypatch):
    for name in ("ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ID", "ELEVENLABS_MODEL_ID"):
        monkeypatch.delenv(name, raising=False)
    voice.get_voice.cache_clear()
    plan = verified_plan()
    assert generate(plan, status=503)["error"]["code"] == "PROVIDER_UNAVAILABLE"
    voice.get_voice.cache_clear()


class Server:
    """A stand-in for ElevenLabs that records what the real client sends."""

    def __init__(self, status=200, body=MP3, content_type="audio/mpeg"):
        seen = self.seen = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                sent = json.loads(self.rfile.read(int(self.headers["content-length"])))
                seen.append((self.path, self.headers["xi-api-key"], sent))
                self.send_response(status)
                self.send_header("content-type", content_type)
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.voice = ElevenLabsVoice("secret-key", "voice-1", "model-1",
                                     base_url=f"http://127.0.0.1:{self.server.server_port}")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()


def test_client_sends_the_documented_request():
    with Server() as server:
        assert server.voice.synthesize("காலையில்") == MP3
    [(path, key, sent)] = server.seen
    assert path == "/v1/text-to-speech/voice-1?output_format=mp3_44100_128"
    assert key == "secret-key" and sent == {"text": "காலையில்", "model_id": "model-1"}


@pytest.mark.parametrize("status,body,content_type,expected", [
    (429, b'{"detail":{"status":"too_many_concurrent_requests"}}', "application/json", 429),
    (401, b'{"detail":{"status":"quota_exceeded"}}', "application/json", 429),
    (401, b'{"detail":{"status":"invalid_api_key"}}', "application/json", 503),
    (500, b"oops", "text/plain", 503),
    (200, b"", "audio/mpeg", 503),
    (200, b'{"detail":"not audio"}', "application/json", 503),
], ids=["busy", "out-of-credits", "bad-key", "server-error", "empty", "not-audio"])
def test_client_failures_are_reported_once(status, body, content_type, expected):
    with Server(status, body, content_type) as server:
        with pytest.raises(ApiError) as failed:
            server.voice.synthesize("x")
    assert failed.value.status == expected
    assert len(server.seen) == 1  # a failed request may still be billed, so never retried
