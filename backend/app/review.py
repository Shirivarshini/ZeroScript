"""Applies the pharmacist's edits to the stored draft. The server keeps what it owns."""
from app.errors import ApiError
from app.models import Instruction, Medication
from app.scripts_ta import build_script
from app.store import new_id


def _invalid(message: str, field: str) -> ApiError:
    return ApiError(422, "INVALID_INPUT", message, field_ids=[field])


def _fields(instruction: Instruction):
    return (instruction.quantity, instruction.unit, instruction.time_period, instruction.meal_relation)


def script_for(sent: Instruction, stored: Instruction | None) -> str | None:
    """Keeps the pharmacist's wording unless it is missing or describes the old fields."""
    text = (sent.spoken_script or "").strip() or None
    outdated = (stored is not None and _fields(stored) != _fields(sent)
                and text == stored.spoken_script)
    return build_script(*_fields(sent)) if text is None or outdated else text


def apply_edits(stored: list[Medication], sent: list[Medication]) -> list[Medication]:
    known = {med.id: med for med in stored}
    seen: set[str] = set()
    result = []
    for med in sent:
        old = known.get(med.id)
        if med.id and (old is None or med.id in seen):
            raise _invalid("This medicine is not part of the plan.", "medications.id")
        seen.add(med.id)
        old_instructions = {item.id: item for item in old.instructions} if old else {}

        instructions = []
        for item in med.instructions:
            previous = old_instructions.get(item.id)
            if item.id and (previous is None or item.id in seen):
                raise _invalid("This instruction is not part of the medicine.", "instructions.id")
            seen.add(item.id)
            instructions.append(item.model_copy(update={
                "id": item.id or new_id(), "spoken_script": script_for(item, previous)}))
        seen.discard("")

        photo = old.package_photo_id if old else None  # only the upload route sets this
        renamed = old is not None and old.medicine_name != med.medicine_name
        result.append(med.model_copy(update={
            "id": med.id or new_id(),
            "source_text": old.source_text if old else med.source_text,
            "package_photo_id": photo,
            "identity_verified": med.identity_verified and photo is not None and not renamed,
            "instructions": instructions}))
    return result
