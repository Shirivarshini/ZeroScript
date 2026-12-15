"""Checks S3: a fictional prescription becomes an editable draft, through a running server.

    python scripts/check_gemini.py                  # draws its own fictional prescription
    python scripts/check_gemini.py path/to/image    # or reads this image

Start the server with scripts/run_server.py first. Leaves one test plan behind.
"""
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from check_supabase import check, sign_in

LINES = [
    "FICTIONAL PRESCRIPTION - for software testing only",
    "",
    "1. FICTIONAL MEDICINE A",
    "   One tablet in the morning after food.",
    "",
    "2. FICTIONAL MEDICINE B",
    "   One capsule at night.",
]
EXPECTED = [("A", 1, "tablet", "morning", "after_food"), ("B", 1, "capsule", "night", "unspecified")]


def drawn_prescription() -> bytes:
    image = Image.new("RGB", (1000, 560), "white")
    pen, font = ImageDraw.Draw(image), ImageFont.load_default(size=32)
    for number, line in enumerate(LINES):
        pen.text((50, 50 + number * 60), line, fill="black", font=font)
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def main() -> None:
    own_image = len(sys.argv) > 1
    image = Path(sys.argv[1]).read_bytes() if own_image else drawn_prescription()
    with sign_in() as server:
        created = server.post("/api/plans", json={"reference_code": "GEMINI-CHECK"})
        check("create plan", created.status_code == 201, created.text)
        path = f"/api/plans/{created.json()['plan']['id']}"
        uploaded = server.post(path + "/source", data={"expected_revision": "1"},
                               files={"file": ("prescription", image)})
        check("upload prescription", uploaded.status_code == 200, uploaded.text)
        read = server.post(path + "/extract", json={"expected_revision": 2})
        check("read prescription", read.status_code == 200, read.text)

    medicines = read.json()["plan"]["medications"]
    for medicine in medicines:
        print(f"\n  {medicine['medicine_name']}: {medicine['source_text']!r}")
        for item in medicine["instructions"]:
            print(f"    {item['quantity']} {item['unit']}, {item['time_period']}, {item['meal_relation']}")
        if medicine["review_issues"]:
            print(f"    flagged: {medicine['review_issues']}")
    print()
    if own_image:
        print("Compare the lines above with your image.")
        return
    found = [((m["medicine_name"] or "")[-1:].upper(), i["quantity"], i["unit"], i["time_period"],
              i["meal_relation"]) for m in medicines for i in m["instructions"]]
    check("matches the drawn prescription", found == EXPECTED, f"got {found}")


if __name__ == "__main__":
    main()
