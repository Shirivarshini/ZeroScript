"""Measures how well prescription reading works, and writes evaluation-results.md.

    python scripts/evaluate_extraction.py --model <name set on the server>
    python scripts/evaluate_extraction.py --model <name> --audio     # also times recording
    python scripts/evaluate_extraction.py --model <name> --showme    # adds Show Me results to the report
    python scripts/evaluate_extraction.py --showme-only              # only prints the Show Me summary

The test set is 24 fictional prescriptions drawn by this script (typed English text, some tilted or
blurred). It is a small synthetic check, not clinical evidence. Uses Gemini quota, and with --audio a
little ElevenLabs credit. Start the server with scripts/run_server.py first.
"""
import io
import json
import statistics
import sys
import time
from datetime import date, datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from PIL.PngImagePlugin import PngInfo

from check_review import package
from check_supabase import sign_in

REPORT = Path(__file__).resolve().parents[2] / "evaluation-results.md"
WORD = {1: "one", 2: "two"}
WHEN = {"morning": ["in the morning", "every morning"], "afternoon": ["at midday", "in the afternoon"],
        "night": ["at night", "at bedtime"]}
MEAL = {"before_food": "before food", "with_food": "with food", "after_food": "after food",
        "unspecified": ""}
BLANK = None


def item(quantity, unit, time, meal="unspecified"):
    return {"quantity": quantity, "unit": unit, "time_period": time, "meal_relation": meal}


def med(name, *items, flags=()):
    return {"name": f"FICTIONAL MEDICINE {name}", "items": list(items), "flags": list(flags)}


def sentence(entry, variant):
    parts = []
    for i in entry["items"]:
        unit = i["unit"] + ("s" if i["quantity"] and i["quantity"] > 1 else "")
        when = WHEN[i["time_period"]][variant % 2] if i["time_period"] else ""
        parts.append(" ".join(filter(None, [WORD.get(i["quantity"], ""), unit, when,
                                            MEAL.get(i["meal_relation"], "")])))
    return " and ".join(parts) + "."


def written(meds, variant=0):
    lines = ["FICTIONAL PRESCRIPTION - for software testing only", ""]
    for number, entry in enumerate(meds, 1):
        lines += [f"{number}. {entry['name']}", "   " + sentence(entry, variant + number), ""]
    return lines


A, B, C = "A", "B", "C"
CLEAN = [
    ("clean", [med(A, item(1, "tablet", "morning", "after_food"))]),
    ("clean", [med(A, item(2, "tablet", "night", "with_food"))]),
    ("clean", [med(A, item(1, "capsule", "afternoon", "before_food"))]),
    ("clean", [med(A, item(1, "tablet", "morning", "after_food")), med(B, item(1, "capsule", "night"))]),
    ("clean", [med(A, item(1, "tablet", "morning", "before_food")),
               med(B, item(2, "tablet", "afternoon", "with_food")),
               med(C, item(1, "capsule", "night", "after_food"))]),
    ("clean", [med(A, item(2, "capsule", "morning", "after_food"))]),
    ("clean", [med(A, item(1, "tablet", "night", "before_food")), med(B, item(1, "tablet", "afternoon"))]),
    ("clean", [med(A, item(1, "tablet", "morning", "with_food")), med(B, item(2, "capsule", "night", "after_food"))]),
    ("clean", [med(A, item(1, "capsule", "morning"), item(1, "capsule", "night"))]),
    ("clean", [med(A, item(1, "tablet", "morning", "after_food"), item(1, "tablet", "night", "after_food"))]),
    ("clean", [med(A, item(1, "tablet", "afternoon", "after_food"))]),
    ("clean", [med(A, item(2, "tablet", "morning")), med(B, item(1, "capsule", "afternoon", "with_food")),
               med(C, item(1, "tablet", "night", "before_food"))]),
]
DEGRADED = [("tilted", CLEAN[0][1]), ("tilted", CLEAN[3][1]), ("blurred", CLEAN[4][1])]


def free(lines, meds, category):
    return (category, meds, lines)


def header(*rest):
    return ["FICTIONAL PRESCRIPTION - for software testing only", "", *rest]


MISSING_AND_ODD = [
    free(header("1. FICTIONAL MEDICINE A", "   One tablet in the morning."),
         [med(A, item(1, "tablet", "morning", "unspecified"))], "missing meal instruction"),
    free(header("1. FICTIONAL MEDICINE A", "   One tablet daily."),
         [med(A, item(1, "tablet", BLANK, "unspecified"))], "missing time of day"),
    free(header("1. FICTIONAL MEDICINE A", "   One tablet twice daily after food."),
         [med(A, item(1, "tablet", BLANK, "after_food"))], "frequency without times"),
    free(header("1. FICTIONAL MEDICINE A", "   One in the morning after food."),
         [med(A, item(1, BLANK, "morning", "after_food"))], "missing unit"),
    free(header("1. FICTIONAL MEDICINE A", "   One tablet when needed for pain."),
         [med(A, item(1, "tablet", BLANK), flags=["UNSUPPORTED_SCHEDULE"])], "unsupported schedule"),
    free(header("1. FICTIONAL MEDICINE A", "   Two tablets for 3 days, then one tablet for 3 days,",
                "   then stop."),
         [med(A, item(BLANK, "tablet", BLANK), flags=["UNSUPPORTED_SCHEDULE"])], "unsupported schedule"),
    free(header("1. FICTIONAL MEDICINE A", "   Three tablets in the morning after food."),
         [med(A, item(3, "tablet", "morning", "after_food"), flags=["UNSUPPORTED_SCHEDULE"])],
         "unsupported schedule"),
    free(header("1. FICTIONAL MEDICINE A", "   Half a tablet at night after food."),
         [med(A, item(BLANK, "tablet", "night", "after_food"), flags=["UNSUPPORTED_SCHEDULE"])],
         "unsupported schedule"),
    free(header(), None, "more than three medicines"),   # the picture is drawn in draw()
]


def build_cases():
    cases = []
    for number, (category, meds) in enumerate(CLEAN, 1):
        cases.append({"id": f"{number:02d}", "category": category, "meds": meds,
                      "lines": written(meds, number), "look": "clean"})
    for number, (category, meds) in enumerate(DEGRADED, 1 + len(CLEAN)):
        cases.append({"id": f"{number:02d}", "category": category, "meds": meds,
                      "lines": written(meds, number), "look": category})
    for number, (category, meds, lines) in enumerate(MISSING_AND_ODD, 1 + len(CLEAN) + len(DEGRADED)):
        cases.append({"id": f"{number:02d}", "category": category, "meds": meds, "lines": lines,
                      "look": "clean"})
    return cases


def draw(case, with_oracle=False) -> bytes:
    lines = case["lines"]
    if case["category"] == "more than three medicines":
        lines = header(*[line for n, c in enumerate("ABCD", 1) for line in
                         (f"{n}. FICTIONAL MEDICINE {c}", "   One tablet in the morning.", "")])
    image = Image.new("RGB", (1100, 90 + 52 * len(lines)), "white")
    pen, font = ImageDraw.Draw(image), ImageFont.load_default(size=32)
    for number, line in enumerate(lines):
        pen.text((50, 40 + number * 52), line, fill="black", font=font)
    if case["look"] == "tilted":
        image = image.rotate(2.5, expand=True, fillcolor="white")
    if case["look"] == "blurred":
        image = image.rotate(1.5, expand=True, fillcolor="white").filter(ImageFilter.GaussianBlur(2.2))
    info = None
    if with_oracle:   # only for testing this script against a stand-in; never sent to real Gemini
        info = PngInfo()
        info.add_text("oracle", json.dumps(ideal_reply(case)))
    out = io.BytesIO()
    image.save(out, "PNG", pnginfo=info)
    return out.getvalue()


def ideal_reply(case) -> dict:
    meds = case["meds"] or [med(c, item(1, "tablet", "morning")) for c in "ABCD"]
    return {"medications": [{
        "source_text": entry["name"], "medicine_name": entry["name"], "duration_text": None,
        "review_issues": entry["flags"],
        "instructions": [dict(i) for i in entry["items"]]} for entry in meds]}


def score(case, status, plan):
    """Returns (fields_right, fields_total, blanks_kept, blanks_total, flagged_ok, notes)."""
    expected = case["meds"]
    if expected is None:
        return 0, 0, 0, 0, status == 422, ["refused" if status == 422 else f"status {status}"]
    if status != 200:
        return 0, 0, 0, 0, False, [f"status {status}"]
    got = plan["medications"]
    right = total = kept = blanks = 0
    flagged = True
    notes = []
    for index, entry in enumerate(expected):
        found = got[index] if index < len(got) else None
        total += 1
        name = (found or {}).get("medicine_name") or ""
        if entry["name"].upper() in name.upper() and name:
            right += 1
        elif found:
            notes.append(f"name '{name}'")
        if entry["flags"]:
            flagged = flagged and bool(found) and bool(set(entry["flags"]) & set(found["review_issues"]))
            if not flagged:
                notes.append("unsupported schedule not flagged")
            continue   # the pharmacist handles these: only the flag is scored
        for position, want in enumerate(entry["items"]):
            have = (found["instructions"][position] if found and position < len(found["instructions"])
                    else {})
            for field in ("quantity", "unit", "time_period", "meal_relation"):
                total += 1
                value, target = have.get(field), want[field]
                same = value == target or (field == "meal_relation" and target == "unspecified"
                                          and value == "needs_review")
                right += same
                if target in (None, "unspecified"):
                    blanks += 1
                    kept += same
                if not same:
                    notes.append(f"{field}: wanted {target}, got {value}")
    return right, total, kept, blanks, flagged, notes


def run_cases(server, model, pause):
    rows = []
    for case in build_cases():
        created = server.post("/api/plans", json={"reference_code": f"EVAL-{case['id']}"}).json()["plan"]
        path = f"/api/plans/{created['id']}"
        server.post(path + "/source", data={"expected_revision": "1"}, files={
            "file": ("p.png", draw(case, "--with-oracle" in sys.argv), "image/png")})
        for attempt in (1, 2):
            started = time.monotonic()
            response = server.post(path + "/extract", json={"expected_revision": 2})
            seconds = time.monotonic() - started
            if response.status_code != 429 or attempt == 2:
                break
            time.sleep(45)    # the reading limit: wait once, then try again
        status = response.status_code
        plan = response.json().get("plan") if status == 200 else None
        right, total, kept, blanks, flagged, notes = score(case, status, plan)
        rows.append({**case, "status": status, "seconds": seconds, "right": right, "total": total,
                     "kept": kept, "blanks": blanks, "flagged": flagged, "notes": notes})
        print(f"{case['id']} {case['category']:<28} {status}  {seconds:5.1f} s  {right}/{total}  "
              + ("; ".join(notes)[:70]))
        time.sleep(pause)
    return rows


def percent(a, b):
    return "n/a" if not b else f"{100 * a / b:.0f}% ({a} of {b})"


def audio_times(server):
    def medicine(name, time_):
        return {"id": "", "medicine_name": name, "instructions": [item(1, "tablet", time_, "after_food")
                | {"id": ""}]}

    body = server.post("/api/plans", json={"reference_code": "EVAL-AUDIO"}).json()
    path = f"/api/plans/{body['plan']['id']}"
    revision = lambda: {"expected_revision": body["plan"]["draft_revision"]}
    body = server.patch(path, json={**revision(), "medications": [
        medicine("FICTIONAL A", "morning"), medicine("FICTIONAL B", "afternoon"),
        medicine("FICTIONAL C", "night")]}).json()
    for med_, shape in zip(body["plan"]["medications"], ("circle", "triangle", "circle")):
        body = server.post(path + "/package-photo", files={"file": ("p.png", package(shape))},
                           data={**revision(), "medication_id": med_["id"]}).json()
    meds = body["plan"]["medications"]
    for med_ in meds:
        med_["identity_verified"] = True
    body = server.patch(path, json={**revision(), "medications": meds}).json()
    body = server.post(path + "/verify", json=revision()).json()
    times = []
    for med_ in body["plan"]["medications"]:
        started = time.monotonic()
        reply = server.post(path + "/audio", json={**revision(), "instruction_id": med_["instructions"][0]["id"]})
        times.append(time.monotonic() - started)
        print(f"recording {len(times)}: {reply.status_code}  {times[-1]:.1f} s")
    return times


def showme_summary(server):
    questions = right_first = helped = sessions = 0
    durations = []
    for plan in server.get("/api/plans").json():
        for result in server.get(f"/api/plans/{plan['id']}/checks").json():
            sessions += 1
            answered = [q for q in result["questions"] if q["attempts"]]
            questions += len(answered)
            right_first += sum(q["first_attempt_correct"] for q in answered)
            helped += sum(q["needed_help"] for q in answered)
            if result["completed_at"]:
                span = datetime.fromisoformat(result["completed_at"]) - datetime.fromisoformat(result["started_at"])
                durations.append(span.total_seconds())
    return sessions, questions, right_first, helped, durations


def write_report(rows, model, audio, showme):
    usable = [r for r in rows if r["meds"] is not None]
    extracted = [r for r in usable if r["status"] == 200]
    quota = [r for r in rows if r["status"] == 429]
    lines = [f"# Measured results ({date.today()})", "",
             "Fictional prescriptions only. This is a small synthetic check, not clinical evidence.", "",
             "## How it was measured", "",
             f"- Reading model: `{model}`. Prescriptions: {len(rows)}, drawn by `scripts/evaluate_extraction.py` "
             "as typed English text (12 clean, 3 tilted or blurred, 8 with missing or unsupported "
             "information, 1 with more than three medicines). No handwriting and no photographs.",
             "- A field is right when it equals the value written on the prescription. A medicine counts "
             "its name and, for each dose, quantity, unit, time of day and meal.",
             "- Unsupported schedules (as needed, tapering, three tablets, half a tablet) are scored only "
             "on whether the pharmacist is warned.", "",
             "## Results", "",
             "| Measure | Result |", "|---|---|",
             f"| Prescriptions that gave a usable draft | {percent(len(extracted), len(usable))} |",
             f"| Fields right, all drafts | {percent(sum(r['right'] for r in extracted), sum(r['total'] for r in extracted))} |",
             f"| Fields right, clean images | {percent(sum(r['right'] for r in extracted if r['look'] == 'clean' and r['category'] == 'clean'), sum(r['total'] for r in extracted if r['look'] == 'clean' and r['category'] == 'clean'))} |",
             f"| Fields right, tilted or blurred images | {percent(sum(r['right'] for r in extracted if r['look'] != 'clean'), sum(r['total'] for r in extracted if r['look'] != 'clean'))} |",
             f"| Missing information left blank (not invented) | {percent(sum(r['kept'] for r in extracted), sum(r['blanks'] for r in extracted))} |",
             f"| Unsupported schedules flagged for the pharmacist | {percent(sum(r['flagged'] for r in rows if r['category'] == 'unsupported schedule'), sum(1 for r in rows if r['category'] == 'unsupported schedule'))} |",
             f"| More than three medicines refused | {percent(sum(r['flagged'] for r in rows if r['category'] == 'more than three medicines'), sum(1 for r in rows if r['category'] == 'more than three medicines'))} |"]
    if quota:
        lines.append(f"| Not scored: reading limit reached | {len(quota)} |")
    seconds = sorted(r["seconds"] for r in extracted)
    if seconds:
        lines += [f"| Reading time, median / slowest | {statistics.median(seconds):.1f} s / {seconds[-1]:.1f} s |"]
    if audio:
        lines += [f"| Recording one sentence, median / slowest | {statistics.median(audio):.1f} s / {max(audio):.1f} s ({len(audio)} recordings) |"]
    if showme:
        sessions, questions, right_first, helped, durations = showme
        lines += [f"| Show Me: sessions, questions answered | {sessions}, {questions} |",
                  f"| Show Me: right on the first try | {percent(right_first, questions)} |",
                  f"| Show Me: needed the pharmacist | {percent(helped, questions)} |"]
        if durations:
            lines += [f"| Show Me: median time to finish a session | {statistics.median(durations):.0f} s |"]
    lines += ["", "## Prescription by prescription", "",
              "| # | Kind | Status | Seconds | Fields right | Notes |", "|---|---|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['category']} | {r['status']} | {r['seconds']:.1f} | {r['right']}/{r['total']} | {'; '.join(r['notes'])[:90]} |" for r in rows]
    lines += ["", "## Limits", "",
              "- Twenty-four computer-drawn images is a small sample from one run. Another run, another model "
              "or real handwriting and photographs could score very differently.",
              "- Show Me results measure how people performed on the interaction. They do not show that "
              "anyone understood or took their medicine correctly.",
              "- Nothing here measures reach, cost or medication errors; those remain targets.", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"\nwrote {REPORT.name}")


def main() -> None:
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "not recorded"
    pause = 0 if "--with-oracle" in sys.argv else 4
    with sign_in() as server:
        if "--showme-only" in sys.argv:
            sessions, questions, right_first, helped, durations = showme_summary(server)
            print(f"Show Me: {sessions} sessions, {questions} questions answered, "
                  f"right first time {percent(right_first, questions)}, "
                  f"pharmacist needed {percent(helped, questions)}")
            return
        rows = run_cases(server, model, pause)
        audio = audio_times(server) if "--audio" in sys.argv else None
        showme = showme_summary(server) if "--showme" in sys.argv else None
        write_report(rows, model, audio, showme)


if __name__ == "__main__":
    main()
