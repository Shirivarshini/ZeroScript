"""Checks S7 through a running server: Show Me questions, wrong answers, retry, help, results.

    python scripts/check_showme.py

Start the server with scripts/run_server.py first. Builds and publishes a plan with two medicines,
so it records two sentences (a little ElevenLabs credit), and leaves that plan behind.
"""
from check_review import package
from check_supabase import check, sign_in


def main() -> None:
    def medicine(name, time):
        return {"id": "", "medicine_name": name, "instructions": [
            {"id": "", "quantity": 1, "unit": "tablet", "time_period": time,
             "meal_relation": "after_food"}]}

    with sign_in() as server:
        def step(label, response, status=200):
            check(label, response.status_code == status, response.text)
            return response.json()

        body = step("create plan", server.post(
            "/api/plans", json={"reference_code": "SHOWME-CHECK"}), 201)
        path = f"/api/plans/{body['plan']['id']}"

        def revision():
            return {"expected_revision": body["plan"]["draft_revision"]}

        body = step("enter two medicines", server.patch(path, json={**revision(), "medications": [
            medicine("FICTIONAL MEDICINE A", "morning"), medicine("FICTIONAL MEDICINE B", "night")]}))
        for med, shape in zip(body["plan"]["medications"], ("circle", "triangle")):
            body = step(f"add {shape} photo", server.post(
                path + "/package-photo", files={"file": ("p.png", package(shape))},
                data={**revision(), "medication_id": med["id"]}))
        medicines = body["plan"]["medications"]
        for med in medicines:
            med["identity_verified"] = True
        body = step("confirm identities", server.patch(
            path, json={**revision(), "medications": medicines}))
        body = step("approve the plan", server.post(path + "/verify", json=revision()))
        for number, med in enumerate(body["plan"]["medications"], 1):
            audio = step(f"record sentence {number}", server.post(path + "/audio", json={
                **revision(), "instruction_id": med["instructions"][0]["id"]}))
            step(f"approve recording {number}",
                 server.post(f"/api/audio/{audio['id']}/approve", json=revision()))
        step("publish", server.post(path + "/publish", json=revision()))
        medicine_a = body["plan"]["medications"][0]["id"]

        session = step("start Show Me", server.post(path + "/checks"), 201)
        package_q, time_q = session["questions"]
        check("two questions, package then time",
              [q["kind"] for q in session["questions"]] == ["package", "time"], "")
        check("the morning medicine is asked about", package_q["prompt_clip"] == "q_package_morning",
              package_q["prompt_clip"])
        check("a wrong choice is always available",
              "decoy" in [c["id"] for c in package_q["choices"]], "")
        check("the answers are not revealed", "correct" not in str(session), "")

        def answer(question, choice):
            return step(f"answer {choice[:8]}", server.post(
                f"/api/checks/{session['session_id']}/answers",
                json={"question_id": question["id"], "choice_id": choice}))

        first = answer(package_q, "decoy")
        check("wrong picture asks to try again, with a replay",
              first["outcome"] == "retry" and first["replay_audio_url"], str(first["outcome"]))
        check("the pictures were rearranged",
              [c["id"] for c in first["choices"]] != [c["id"] for c in package_q["choices"]], "")
        second = answer(package_q, medicine_a)
        check("right picture on the second try", second["outcome"] == "correct", second["outcome"])
        answer(time_q, "afternoon")
        helped = answer(time_q, "night")
        check("two wrong answers ask for the pharmacist",
              helped["outcome"] == "help" and helped["replay_audio_url"], helped["outcome"])
        step("a finished question takes no more answers", server.post(
            f"/api/checks/{session['session_id']}/answers",
            json={"question_id": time_q["id"], "choice_id": "morning"}), 422)

        [result] = step("read the results", server.get(path + "/checks"))
        check("the session is complete", bool(result["completed_at"]), "")
        got = [(q["first_attempt_correct"], q["attempts"], q["needed_help"]) for q in result["questions"]]
        check("results match what happened", got == [(False, 2, False), (False, 2, True)], str(got))


if __name__ == "__main__":
    main()
