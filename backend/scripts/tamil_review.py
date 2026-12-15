"""Writes every spoken sentence with its English meaning, for the Tamil reviewer.

    python scripts/tamil_review.py          # writes tamil-review.md in the project folder
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.scripts_ta import CLIPS, build_script

MEAL = {"before_food": "before food", "with_food": "with food", "after_food": "after food",
        "unspecified": ""}


def sheet() -> str:
    lines = ["# Tamil sentences to review", "",
             "Each sentence is read aloud to a patient who cannot read. For each, is the meaning",
             "right, and would it sound natural and respectful when spoken? Write corrections in",
             "the last column.", "",
             "| # | English meaning | Tamil | OK or correction |", "|---|---|---|---|"]
    number = 0
    for quantity, word in ((1, "one"), (2, "two")):
        for unit in ("tablet", "capsule"):
            for time in ("morning", "afternoon", "night"):
                for meal, meal_words in MEAL.items():
                    number += 1
                    noun = unit if quantity == 1 else unit + "s"
                    when = {"morning": "In the morning", "afternoon": "At midday",
                            "night": "At night"}[time]
                    english = " ".join(filter(None, [f"{when}, take {word} {noun}", meal_words]))
                    tamil = build_script(quantity, unit, time, meal)
                    lines.append(f"| {number} | {english}. | {tamil} | |")
    lines += ["", "## Fixed clips", "",
              "The first one describes the pictures; check it against what the screen shows.", "",
              "| Clip | English meaning | Tamil | OK or correction |", "|---|---|---|---|"]
    lines += [f"| {name} | {english} | {tamil} | |" for name, (english, tamil) in CLIPS.items()]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[2] / "tamil-review.md"
    target.write_text(sheet(), encoding="utf-8", newline="\n")
    print(f"wrote {target.name}")
