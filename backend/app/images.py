"""Checks an upload by decoding it, not by trusting its name or declared type."""
import io

from fastapi import UploadFile
from PIL import Image

from app.errors import ApiError

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000  # above any phone photo we expect; protects server memory
FORMATS = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png")}


def read_image(file: UploadFile) -> tuple[bytes, str, str]:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ApiError(413, "FILE_TOO_LARGE", "Use an image of 5 MB or less.", field_ids=["file"])
    invalid = ApiError(422, "INVALID_INPUT", "Use a clear JPG or PNG image.", field_ids=["file"])
    try:
        with Image.open(io.BytesIO(data)) as image:
            kind = FORMATS.get(image.format)
            if image.width * image.height > MAX_PIXELS:
                raise invalid
            image.load()  # fails on cut-off files
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise invalid
    if kind is None:
        raise invalid
    return data, *kind
