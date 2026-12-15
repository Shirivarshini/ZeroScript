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

# Fixed clips shipped with the website: file name -> (English meaning, Tamil). Also unreviewed.
# "intro" must be checked against the pictures the screens actually show.
CLIPS = {
    "intro": (
        "Hello. The rising sun means morning, the sun means midday, the moon means night. "
        "The plate pictures show when to eat. Touch the speaker picture to hear it again.",
        "வணக்கம். உதிக்கும் சூரியன் காலை. சூரியன் மதியம். நிலா இரவு. "
        "தட்டுப் படங்கள் சாப்பாட்டு நேரத்தைக் காட்டும். "
        "மீண்டும் கேட்க ஒலிபெருக்கிப் படத்தைத் தொடுங்கள்."),
    "q_package_morning": (
        "Which medicine do you take in the morning? Touch its picture.",
        "காலையில் எந்த மருந்தை எடுக்க வேண்டும்? அதன் படத்தைத் தொடுங்கள்."),
    "q_package_afternoon": (
        "Which medicine do you take at midday? Touch its picture.",
        "மதியம் எந்த மருந்தை எடுக்க வேண்டும்? அதன் படத்தைத் தொடுங்கள்."),
    "q_package_night": (
        "Which medicine do you take at night? Touch its picture.",
        "இரவில் எந்த மருந்தை எடுக்க வேண்டும்? அதன் படத்தைத் தொடுங்கள்."),
    "q_time": (
        "When do you take this medicine? Touch the right picture.",
        "இந்த மருந்தை எப்போது எடுக்க வேண்டும்? சரியான படத்தைத் தொடுங்கள்."),
    "try_again": (
        "That's all right. Listen once more, then try.",
        "பரவாயில்லை. மீண்டும் ஒருமுறை கேளுங்கள், பிறகு முயற்சி செய்யுங்கள்."),
    "ask_pharmacist": (
        "Please ask your pharmacist for help.",
        "உதவிக்கு மருந்தாளரிடம் கேளுங்கள்."),
}
