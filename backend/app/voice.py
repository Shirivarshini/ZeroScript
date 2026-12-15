"""Turns a sentence into speech with ElevenLabs."""
import logging
import os
from functools import lru_cache

import httpx

from app.errors import ApiError

logger = logging.getLogger(__name__)

API_URL = "https://api.elevenlabs.io"
FORMAT = "mp3_44100_128"
TIMEOUT_SECONDS = 60


def _unavailable(message="Recording failed. Try again."):
    return ApiError(503, "PROVIDER_UNAVAILABLE", message, retryable=True)


class ElevenLabsVoice:
    provider = "elevenlabs"

    def __init__(self, api_key: str, voice_id: str, model_id: str, base_url: str | None = None):
        self.api_key, self.voice_id, self.model_id = api_key, voice_id, model_id
        self.base_url = base_url or API_URL
        self.config = f"{voice_id}/{model_id}"  # part of what makes a recording reusable

    def synthesize(self, text: str) -> bytes:
        """One request only: a failed call may still be billed, so the person decides to retry."""
        try:
            response = httpx.post(
                f"{self.base_url}/v1/text-to-speech/{self.voice_id}",
                params={"output_format": FORMAT}, headers={"xi-api-key": self.api_key},
                json={"text": text, "model_id": self.model_id}, timeout=TIMEOUT_SECONDS)
        except httpx.TransportError as error:
            logger.warning("ElevenLabs unreachable: %s", type(error).__name__)
            raise _unavailable()
        kind = response.headers.get("content-type", "")
        if response.status_code == 200 and kind.startswith("audio/") and response.content:
            return response.content
        logger.warning("ElevenLabs answered %s: %s", response.status_code, response.text[:300])
        if response.status_code == 429 or "quota_exceeded" in response.text:
            raise ApiError(429, "RATE_LIMITED", "The voice limit or credit has run out.",
                           retryable=True)
        if 400 <= response.status_code < 500:
            raise _unavailable("The voice is not set up correctly. Check the server log.")
        raise _unavailable()


class NotConfigured:
    provider = "elevenlabs"

    @property
    def config(self) -> str:
        raise _unavailable("Recording is not set up on the server.")


@lru_cache
def get_voice():
    values = [os.getenv(name) for name in
              ("ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ID", "ELEVENLABS_MODEL_ID")]
    return ElevenLabsVoice(*values) if all(values) else NotConfigured()
