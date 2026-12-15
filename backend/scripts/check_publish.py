"""Checks S6 through a running server: publish, open the patient view, edit, archive.

    python scripts/check_publish.py

Start the server with scripts/run_server.py first. Records one sentence (a little ElevenLabs
credit) and leaves one test plan behind, archived.
"""
import httpx

from check_review import package
from check_supabase import check, sign_in


def main() -> None:
    with sign_in() as server:
        def step(label, response, status=200):
            check(label, response.status_code == status, response.text)
            return response.json()

        body = step("create plan", server.post(
            "/api/plans", json={"reference_code": "PUBLISH-CHECK"}), 201)
        path = f"/api/plans/{body['plan']['id']}"

        def revision():
            return {"expected_revision": body["plan"]["draft_revision"]}

        body = step("enter a medicine", server.patch(path, json={**revision(), "medications": [{
            "id": "", "medicine_name": "FICTIONAL MEDICINE A", "instructions": [{
                "id": "", "quantity": 1, "unit": "tablet", "time_period": "morning",
                "meal_relation": "after_food"}]}]}))
        medicine = body["plan"]["medications"][0]
        body = step("add package photo", server.post(
            path + "/package-photo", files={"file": ("p.png", package("circle"))},
            data={**revision(), "medication_id": medicine["id"]}))
        medicine = body["plan"]["medications"][0]
        medicine["identity_verified"] = True
        body = step("confirm identity", server.patch(
            path, json={**revision(), "medications": [medicine]}))
        step("publish before approval is refused", server.post(
            path + "/publish", json=revision()), 422)
        body = step("approve the plan", server.post(path + "/verify", json=revision()))
        item = body["plan"]["medications"][0]["instructions"][0]
        step("patient view is empty before publishing", server.get(path + "/patient"), 404)
        audio = step("record the sentence", server.post(
            path + "/audio", json={**revision(), "instruction_id": item["id"]}))
        step("publish before listening is refused", server.post(path + "/publish", json=revision()), 422)
        step("approve the recording", server.post(
            f"/api/audio/{audio['id']}/approve", json=revision()))

        published = step("publish", server.post(path + "/publish", json=revision()))
        again = step("publish again", server.post(path + "/publish", json=revision()))
        check("the repeat gave the same version", again == published, f"{again} vs {published}")
        view = step("open the patient view", server.get(path + "/patient"))
        check("it is version 1", view["version_number"] == 1, str(view["version_number"]))
        shown = view["medications"][0]
        picture = httpx.get(shown["package_photo_url"], timeout=60)
        check("the package photo opens", picture.status_code == 200 and picture.content[:4] == b"\x89PNG",
              f"status {picture.status_code}")
        sound = httpx.get(shown["instructions"][0]["audio_url"], timeout=60)
        check("the recording opens", sound.status_code == 200 and len(sound.content) > 1000,
              f"status {sound.status_code}")
        status = step("reopen plan", server.get(path))["plan"]["status"]
        check("status is published", status == "published", status)

        medicine = body["plan"]["medications"][0]
        medicine["instructions"][0]["time_period"] = "night"
        body = step("edit the plan", server.patch(path, json={**revision(), "medications": [medicine]}))
        check("the plan is a draft again", body["plan"]["status"] == "review_required",
              body["plan"]["status"])
        still = step("the patient still sees version 1", server.get(path + "/patient"))
        check("it still says morning",
              still["version_number"] == 1
              and still["medications"][0]["instructions"][0]["time_period"] == "morning",
              str(still["version_number"]))

        step("archive the plan", server.post(path + "/archive"))
        step("the patient view closes", server.get(path + "/patient"), 404)


if __name__ == "__main__":
    main()
