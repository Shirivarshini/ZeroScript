"""Checks S4 through a running server: manual entry, photos, approval, and undoing it.

    python scripts/check_review.py

Start the server with scripts/run_server.py first. Leaves one test plan behind.
"""
import io

from PIL import Image, ImageDraw

from check_supabase import check, sign_in


def package(shape: str) -> bytes:
    image = Image.new("RGB", (300, 300), "white")
    pen = ImageDraw.Draw(image)
    if shape == "circle":
        pen.ellipse((40, 40, 260, 260), fill="royalblue")
    else:
        pen.polygon([(150, 30), (270, 260), (30, 260)], fill="darkorange")
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def main() -> None:
    def medicine(name, unit, time, meal):
        return {"id": "", "medicine_name": name, "instructions": [
            {"id": "", "quantity": 1, "unit": unit, "time_period": time, "meal_relation": meal}]}

    with sign_in() as server:
        created = server.post("/api/plans", json={"reference_code": "REVIEW-CHECK"})
        check("create plan", created.status_code == 201, created.text)
        path = f"/api/plans/{created.json()['plan']['id']}"

        def step(label, response, status=200):
            check(label, response.status_code == status, response.text)
            return response.json()

        body = step("enter two medicines by hand", server.patch(path, json={
            "expected_revision": 1, "medications": [
                medicine("FICTIONAL MEDICINE A", "tablet", "morning", "after_food"),
                medicine("FICTIONAL MEDICINE B", "capsule", "night", "unspecified")]}))
        scripts = [i["spoken_script"] for m in body["plan"]["medications"] for i in m["instructions"]]
        check("Tamil sentences were written", all(scripts), str(scripts))
        step("approval refused without photos", server.post(
            path + "/verify", json={"expected_revision": body["plan"]["draft_revision"]}), 422)

        for med, shape in zip(body["plan"]["medications"], ("circle", "triangle")):
            body = step(f"add {shape} package photo", server.post(
                path + "/package-photo", files={"file": ("p.png", package(shape))},
                data={"expected_revision": str(body["plan"]["draft_revision"]),
                      "medication_id": med["id"]}))
        medicines = body["plan"]["medications"]
        for med in medicines:
            med["identity_verified"] = True
        body = step("confirm both identities", server.patch(path, json={
            "expected_revision": body["plan"]["draft_revision"], "medications": medicines}))
        body = step("approve the plan", server.post(
            path + "/verify", json={"expected_revision": body["plan"]["draft_revision"]}))
        check("status is verified", body["plan"]["status"] == "verified", body["plan"]["status"])

        medicines = body["plan"]["medications"]
        medicines[0]["instructions"][0]["time_period"] = "afternoon"
        body = step("edit after approval", server.patch(path, json={
            "expected_revision": body["plan"]["draft_revision"], "medications": medicines}))
        check("the edit removed the approval", body["plan"]["status"] == "review_required",
              body["plan"]["status"])


if __name__ == "__main__":
    main()
