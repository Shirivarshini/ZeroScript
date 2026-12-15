"""Which recordings still match the draft."""
import hashlib
import json

from app import models as m
from app.store import AudioRow, Store


def script_hash(script: str, language: str, voice_config: str) -> str:
    return hashlib.sha256(json.dumps([script, language, voice_config]).encode()).hexdigest()


def current_audio(plan: m.PlanDraft, rows: list[AudioRow]) -> dict[str, AudioRow]:
    """By instruction ID: recordings made or reused at this revision, saying today's sentence."""
    scripts = {i.id: i.spoken_script for med in plan.medications for i in med.instructions}
    return {row.instruction_id: row for row in rows
            if row.draft_revision == plan.draft_revision and scripts.get(row.instruction_id)
            and row.script_hash == script_hash(scripts[row.instruction_id], plan.language,
                                               row.voice_config)}


def is_approved(row: AudioRow) -> bool:
    return row.approved_revision == row.draft_revision


def to_asset(row: AudioRow, store: Store) -> m.AudioAsset:
    return m.AudioAsset(id=row.id, instruction_id=row.instruction_id,
                        draft_revision=row.draft_revision, script_hash=row.script_hash,
                        provider=row.provider,
                        status="approved" if is_approved(row) else "generated",
                        url=store.audio_url(row.path))
