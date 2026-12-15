"""Tamil sentences spoken for each instruction.

NOT YET REVIEWED. A competent Tamil speaker must check these before any audio is approved.
Write the review sheet with:  python scripts/tamil_review.py
The medicine's name is deliberately not spoken: the highlighted package photo identifies it.
"""

TIME = {"morning": "காலையில்", "afternoon": "மதியம்", "night": "இரவில்"}
MEAL = {"before_food": "சாப்பாட்டுக்கு முன்", "with_food": "சாப்பாட்டுடன்",
        "after_food": "சாப்பாட்டுக்குப் பிறகு", "unspecified": ""}
QUANTITY = {1: "ஒரு", 2: "இரண்டு"}
UNIT = {("tablet", 1): "மாத்திரை", ("tablet", 2): "மாத்திரைகள்",
        ("capsule", 1): "கேப்ஸ்யூல்", ("capsule", 2): "கேப்ஸ்யூல்கள்"}
TAKE = "எடுத்துக்கொள்ளுங்கள்."


def build_script(quantity, unit, time_period, meal_relation) -> str | None:
    """None while anything is unknown: a sentence is never completed by guessing."""
    if not quantity or not unit or not time_period or meal_relation not in MEAL:
        return None
    words = [TIME[time_period], MEAL[meal_relation], QUANTITY[quantity], UNIT[unit, quantity], TAKE]
    return " ".join(word for word in words if word)
