from app.models import BlockingIssue, PlanDraft, Status

STICKY = {"UNSUPPORTED_SCHEDULE", "UNCLEAR_SOURCE"}  # cleared only by the pharmacist

def blocking_issues(plan: PlanDraft) -> list[BlockingIssue]:
    out: list[BlockingIssue] = []
    def add(code: str, field_id: str) -> None:
        out.append(BlockingIssue(code=code, field_id=field_id))
    if not plan.medications:
        add("NO_MEDICATIONS", "medications")
    for m in plan.medications:
        if not m.medicine_name:
            add("NAME_MISSING", f"{m.id}.medicine_name")
        if not m.package_photo_id:
            add("PHOTO_MISSING", f"{m.id}.package_photo_id")
        if not m.identity_verified:
            add("IDENTITY_REVIEW_REQUIRED", f"{m.id}.identity_verified")
        if not m.instructions:
            add("INSTRUCTIONS_MISSING", f"{m.id}.instructions")
        for code in STICKY & set(m.review_issues):
            add(code, m.id)
        for i in m.instructions:
            base = f"{m.id}.instructions.{i.id}"
            for name in ("quantity", "unit", "time_period", "spoken_script"):
                if not getattr(i, name):
                    add(f"{name.upper()}_MISSING", f"{base}.{name}")
            if i.meal_relation == "needs_review":
                add("MEAL_REVIEW_REQUIRED", f"{base}.meal_relation")
    return out


def package_question(meds: list[tuple[str, set[str]]]) -> tuple[str, set[str]]:
    """meds: (medication_id, times). Returns the time asked about and the medicines that are right.

    Prefers a time at which exactly one medicine is taken, so one picture is clearly right.
    """
    order = ["morning", "afternoon", "night"]
    takers = {t: {mid for mid, times in meds if t in times} for t in order}
    used = [t for t in order if takers[t]]
    asked = next((t for t in used if len(takers[t]) == 1), used[0])
    return asked, takers[asked]


def outcome(attempt: int, correct: bool) -> str:
    if correct:
        return "correct"
    return "retry" if attempt == 1 else "help"


def plan_status(plan: PlanDraft, approved_revision: int | None = None,
                audio_approved: dict[str, bool] | None = None,
                published_revision: int | None = None) -> Status:
    """Worked out from stored facts, never set by a client.

    published_revision: the revision of the newest published version, if any.

    audio_approved: for each instruction with a current recording, whether it is approved.
    """
    if published_revision == plan.draft_revision:
        return "published"
    if approved_revision == plan.draft_revision:
        wanted = [i.id for med in plan.medications for i in med.instructions]
        recorded = audio_approved or {}
        if wanted and all(recorded.get(item) for item in wanted):
            return "ready_to_publish"
        if recorded:
            return "audio_pending"
        return "verified"
    return "review_required" if plan.source_file_id or plan.medications else "draft"
