"""Records the seven fixed clips into frontend/public/clips/ (uses ElevenLabs credit).

    python scripts/make_clips.py           # only the clips that are missing
    python scripts/make_clips.py --again   # record all of them again, after wording changes

A Tamil speaker must check the wording first and listen to the results.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.errors import ApiError
from app.scripts_ta import CLIPS
from app.voice import ElevenLabsVoice
from run_server import set_up_voice, stop

TARGET = Path(__file__).resolve().parents[2] / "frontend" / "public" / "clips"


def main() -> None:
    set_up_voice()
    values = [os.getenv(name) for name in
              ("ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ID", "ELEVENLABS_MODEL_ID")]
    if not all(values):
        stop("an ElevenLabs key, voice and model are needed.")
    voice = ElevenLabsVoice(*values)
    TARGET.mkdir(parents=True, exist_ok=True)
    for name, (_, tamil) in CLIPS.items():
        path = TARGET / f"{name}.mp3"
        if path.exists() and "--again" not in sys.argv:
            print(f"kept   {path.name}")
            continue
        try:
            path.write_bytes(voice.synthesize(tamil))
        except ApiError as error:
            stop(f"{name}: {error.body.message}")
        print(f"wrote  {path.name}")


if __name__ == "__main__":
    main()
