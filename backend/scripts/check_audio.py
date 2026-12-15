"""Checks S5 through a running server: record, listen, approve, reuse (uses ElevenLabs credit).

    python scripts/check_audio.py

Start the server with scripts/run_server.py first. Saves the recordings in audio-samples/ so a
Tamil speaker can listen, and leaves one test plan behind.
"""
from pathlib import Path

import httpx

from check_review import package
from check_supabase import check, sign_in

SAMPLES = Path(__file__).resolve().parents[2] / "audio-samples"


def main() -> None:
    def medicine(name, unit, time, meal):
        return {"id": "", "medicine_name": name, "instructions": [
            {"id": "", "quantity": 1, "unit": unit, "time_period": time, "meal_relation": meal}]}

    with sign_in() as server:
        def step(label, response, status=200):
            check(label, response.status_code == status, response.text)
            return response.json()

        body = step("create plan", server.post(
            "/api/plans", json={"reference_code": "AUDIO-CHECK"}), 201)
        path = f"/api/plans/{body['plan']['id']}"

        def revision():
            return {"expected_revision": body["plan"]["draft_revision"]}

        body = step("enter two medicines", server.patch(path, json={**revision(), "medications": [
            medicine("FICTIONAL MEDICINE A", "tablet", "morning", "after_food"),
            medicine("FICTIONAL MEDICINE B", "capsule", "night", "unspecified")]}))
        for med, shape in zip(body["plan"]["medications"], ("circle", "triangle")):
            body = step(f"add {shape} photo", server.post(
                path + "/package-photo", files={"file": ("p.png", package(shape))},
                data={**revision(), "medication_id": med["id"]}))
        for med in body["plan"]["medications"]:
            med["identity_verified"] = True
        body = step("confirm identities", server.patch(
            path, json={**revision(), "medications": body["plan"]["medications"]}))
        body = step("approve the plan", server.post(path + "/verify", json=revision()))

        SAMPLES.mkdir(exist_ok=True)
        first = None
        for number, med in enumerate(body["plan"]["medications"], 1):
            ask = {**revision(), "instruction_id": med["instructions"][0]["id"]}
            audio = step(f"record sentence {number}", server.post(path + "/audio", json=ask))
            sound = httpx.get(audio["url"], timeout=60)
            check(f"download recording {number}", sound.status_code == 200 and len(sound.content) > 1000,
                  f"status {sound.status_code}, {len(sound.content)} bytes")
            (SAMPLES / f"instruction-{number}.mp3").write_bytes(sound.content)
            step(f"approve recording {number}",
                 server.post(f"/api/audio/{audio['id']}/approve", json=revision()))
            first = first or (ask, audio)

        ready = step("reopen plan", server.get(path))
        check("status is ready_to_publish", ready["plan"]["status"] == "ready_to_publish",
              ready["plan"]["status"])
        again = step("ask for the same recording again", server.post(path + "/audio", json=first[0]))
        check("it was reused, not recorded again", again["id"] == first[1]["id"], again["id"])

        old = revision()
        medicines = body["plan"]["medications"]
        medicines[0]["instructions"][0]["time_period"] = "afternoon"
        body = step("change a time", server.patch(path, json={**old, "medications": medicines}))
        step("old recording can no longer be approved",
             server.post(f"/api/audio/{first[1]['id']}/approve", json=revision()), 422)


if __name__ == "__main__":
    main()
