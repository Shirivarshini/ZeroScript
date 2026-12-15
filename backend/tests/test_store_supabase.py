"""Runs the real Supabase library against a local stand-in, to check what it sends."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest
from supabase import create_client

from app.auth import supabase_verifier
from app.errors import ApiError
from app.models import PlanDraft
from app.store import StaleRevision
from app.store_supabase import SupabaseStore

ROW = {"id": "p1", "owner_id": "u1", "reference_code": "R", "draft_revision": 2,
       "approved_revision": None, "archived_at": None,
       "draft": {"id": "p1", "reference_code": "R", "draft_revision": 1}}


class FakeSupabase(BaseHTTPRequestHandler):
    requests: list = []
    replies: list = []

    def handle_any(self):
        body = self.rfile.read(int(self.headers.get("content-length") or 0))
        url = urlsplit(self.path)
        self.requests.append((self.command, url.path, parse_qs(url.query), body))
        reply = self.replies.pop(0)
        status, reply = reply if isinstance(reply, tuple) else (200, reply)
        payload = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = do_POST = do_PATCH = do_DELETE = handle_any

    def log_message(self, *args):
        pass


@pytest.fixture
def fake():
    FakeSupabase.requests, FakeSupabase.replies = [], []
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeSupabase)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    client = create_client(f"http://127.0.0.1:{server.server_port}", "test.service.key")
    yield FakeSupabase, SupabaseStore(client)
    server.shutdown()
    server.server_close()


def test_save_is_one_update_conditional_on_the_revision(fake):
    server, store = fake
    server.replies.append([ROW])
    row = store.save_draft("p1", 1, PlanDraft(id="p1", reference_code="R"))
    [(method, path, query, body)] = server.requests
    assert (method, path) == ("PATCH", "/rest/v1/plans")
    assert query["id"] == ["eq.p1"] and query["draft_revision"] == ["eq.1"]
    sent = json.loads(body)
    assert sent["draft_revision"] == 2 and sent["approved_revision"] is None
    assert row.draft.draft_revision == 2


def test_update_matching_no_row_is_stale(fake):
    server, store = fake
    server.replies.append([])
    with pytest.raises(StaleRevision):
        store.save_draft("p1", 1, PlanDraft(id="p1", reference_code="R"))


def test_list_is_filtered_by_owner(fake):
    server, store = fake
    server.replies.append([ROW])
    assert [r.id for r in store.list_plans("u1")] == ["p1"]
    assert server.requests[0][2]["owner_id"] == ["eq.u1"]


def test_missing_plan_is_none(fake):
    server, store = fake
    server.replies.append([])
    assert store.get_plan("nope") is None


def test_upload_goes_to_the_private_bucket_and_is_signed_for_an_hour(fake):
    server, store = fake
    server.replies += [{"Key": "private/p1/a.png", "Id": "1"}, [{"id": "a"}]]
    asset_id = store.put_asset("p1", "u1", "source", b"bytes", "image/png", "png")
    upload, insert = server.requests
    assert upload[1] == f"/storage/v1/object/private/p1/{asset_id}.png"
    assert insert[1] == "/rest/v1/assets"
    server.replies += [[{"path": f"p1/{asset_id}.png"}], {"signedURL": "/object/sign/private/x?token=t"}]
    assert "token=t" in store.signed_url(asset_id)
    assert json.loads(server.requests[-1][3]) == {"expiresIn": "3600"} or \
        json.loads(server.requests[-1][3]) == {"expiresIn": 3600}


USER = {"id": "11111111-1111-1111-1111-111111111111", "aud": "authenticated", "app_metadata": {},
        "user_metadata": {}, "created_at": "2026-01-01T00:00:00Z"}


def test_sign_in_check_asks_supabase_about_the_callers_token(fake):
    server, store = fake
    server.replies.append(USER)
    assert supabase_verifier(store.client)("caller.access.token") == USER["id"]
    assert server.requests[0][1] == "/auth/v1/user"


@pytest.mark.parametrize("status", [401, 403])
def test_token_supabase_rejects_means_sign_in_again(fake, status):
    server, store = fake
    server.replies.append((status, {"code": status, "msg": "invalid JWT"}))
    with pytest.raises(ApiError) as refused:
        supabase_verifier(store.client)("forged.access.token")
    assert refused.value.status == 401


def test_supabase_outage_is_not_reported_as_a_bad_sign_in(fake):
    server, store = fake
    server.replies.append((503, {"msg": "down"}))
    with pytest.raises(ApiError) as unavailable:
        supabase_verifier(store.client)("caller.access.token")
    assert unavailable.value.status == 503


def test_source_image_is_read_back_from_the_private_bucket(fake):
    server, store = fake
    server.replies += [[{"path": "p1/a.jpg", "content_type": "image/jpeg"}], {"raw": 1}]
    data, content_type = store.read_asset("a")
    assert content_type == "image/jpeg" and b"raw" in data
    assert server.requests[-1][1] == "/storage/v1/object/private/p1/a.jpg"


def test_approval_records_the_reviewer_then_marks_that_revision_only(fake):
    server, store = fake
    server.replies += [[{}], [{**ROW, "approved_revision": 2}]]
    assert store.approve("p1", 2, "u1").approved_revision == 2
    record, update = server.requests
    assert record[:2] == ("POST", "/rest/v1/verifications")
    assert record[2]["on_conflict"] == ["plan_id,draft_revision"]
    assert json.loads(record[3])["reviewer_id"] == "u1"
    assert update[:2] == ("PATCH", "/rest/v1/plans") and update[2]["draft_revision"] == ["eq.2"]


def test_approving_an_old_revision_is_stale(fake):
    server, store = fake
    server.replies += [[{}], []]
    with pytest.raises(StaleRevision):
        store.approve("p1", 1, "u1")


AUDIO = {"id": "a1", "plan_id": "p1", "instruction_id": "i1", "draft_revision": 2,
         "language": "ta", "script_hash": "h", "voice_config": "v/m", "provider": "elevenlabs",
         "path": "p1/audio/a1.mp3", "status": "generated", "approved_revision": None,
         "approved_by": None}


def test_recording_is_stored_privately_then_listed_in_the_table(fake):
    server, store = fake
    server.replies += [{"Key": "k", "Id": "1"}, [AUDIO]]
    assert store.add_audio("p1", "i1", 2, "ta", "h", "v/m", "elevenlabs", b"mp3").instruction_id == "i1"
    upload, insert = server.requests
    assert upload[1].startswith("/storage/v1/object/private/p1/audio/") and upload[1].endswith(".mp3")
    assert insert[:2] == ("POST", "/rest/v1/audio_assets")


def test_recording_made_twice_at_once_keeps_one(fake):
    server, store = fake
    server.replies += [{"Key": "k", "Id": "1"}, (409, {"code": "23505", "message": "duplicate",
                       "details": None, "hint": None}), {"message": "ok"}, [AUDIO]]
    assert store.add_audio("p1", "i1", 2, "ta", "h", "v/m", "elevenlabs", b"mp3").id == "a1"
    assert server.requests[2][0] == "DELETE"  # the extra file is removed


def test_audio_approval_only_applies_to_the_same_revision(fake):
    server, store = fake
    server.replies.append([])
    with pytest.raises(StaleRevision):
        store.approve_audio("a1", 1, "u1")
    assert server.requests[0][2]["draft_revision"] == ["eq.1"]


VERSION = {"id": "v1", "plan_id": "p1", "draft_revision": 2, "version_number": 1,
           "payload": {"medications": []}}


def test_publishing_numbers_the_next_version(fake):
    server, store = fake
    server.replies += [[{"version_number": 3}], [{**VERSION, "version_number": 4}]]
    assert store.publish("p1", 5, {"medications": []}).version_number == 4
    lookup, insert = server.requests
    assert lookup[2]["order"] == ["version_number.desc"] and lookup[2]["limit"] == ["1"]
    assert json.loads(insert[3])["version_number"] == 4 and json.loads(insert[3])["draft_revision"] == 5


def test_publishing_the_same_revision_again_returns_the_first_version(fake):
    server, store = fake
    taken = (409, {"code": "23505", "message": "duplicate", "details": None, "hint": None})
    server.replies += [[], taken, [VERSION]]
    assert store.publish("p1", 2, {"medications": []}).id == "v1"
    assert server.requests[-1][2]["draft_revision"] == ["eq.2"]


def test_two_publishes_racing_for_a_number_retry_with_the_next(fake):
    server, store = fake
    taken = (409, {"code": "23505", "message": "duplicate", "details": None, "hint": None})
    server.replies += [[], taken, [], [], [{**VERSION, "version_number": 2}]]
    assert store.publish("p1", 3, {"medications": []}).version_number == 2


def test_latest_version_and_archive(fake):
    server, store = fake
    server.replies += [[VERSION]]
    assert store.latest_published("p1").version_number == 1
    assert server.requests[0][2]["order"] == ["version_number.desc"]
    server.replies += [[{**ROW, "archived_at": "2026-12-15T00:00:00Z"}]]
    store.archive("p1")
    assert server.requests[1][:2] == ("PATCH", "/rest/v1/plans")
    assert "archived_at" in json.loads(server.requests[1][3])


CHECK = {"id": "c1", "plan_id": "p1", "version_id": "v1", "questions": [{"id": "q1"}],
         "attempts": [], "started_at": "2026-12-15T09:00:00+00:00", "completed_at": None}


def test_session_is_created_with_its_questions(fake):
    server, store = fake
    server.replies.append([CHECK])
    check = store.create_check("p1", "v1", [{"id": "q1"}])
    assert check.questions == [{"id": "q1"}] and check.completed_at is None
    sent = json.loads(server.requests[0][3])
    assert server.requests[0][:2] == ("POST", "/rest/v1/check_sessions")
    assert sent["version_id"] == "v1" and sent["questions"] == [{"id": "q1"}]


def test_session_is_read_and_listed_oldest_first(fake):
    server, store = fake
    server.replies += [[CHECK], [CHECK], []]
    assert store.get_check("c1").plan_id == "p1"
    assert [c.id for c in store.list_checks("p1")] == ["c1"]
    assert server.requests[1][2]["order"] == ["started_at.asc"]
    assert store.get_check("nope") is None


def test_answers_are_saved_on_the_session(fake):
    server, store = fake
    server.replies.append([{**CHECK, "attempts": [{"question_id": "q1"}]}])
    store.save_check("c1", [{"question_id": "q1"}], "2026-12-15T09:01:00+00:00")
    sent = json.loads(server.requests[0][3])
    assert server.requests[0][:2] == ("PATCH", "/rest/v1/check_sessions")
    assert sent["attempts"] == [{"question_id": "q1"}] and sent["completed_at"].startswith("2026-12-15")


def test_all_versions_of_a_plan_are_listed(fake):
    server, store = fake
    server.replies.append([VERSION])
    assert [v.version_number for v in store.list_published("p1")] == [1]
