import cv2
import numpy as np

from .errors import HTTPException

MAX_BYTES = 15 * 1024 * 1024
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
BRF_EXT = (".brf", ".brl")


def read_and_validate(data: bytes, filename: str):
    if not data:
        raise HTTPException(400, "The uploaded file is empty.")

    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is too large (limit 15 MB).")

    name = (filename or "").lower()

    if name.endswith(BRF_EXT):
        try:
            return "brf", data.decode("ascii"), data
        except UnicodeDecodeError:
            raise HTTPException(400, "BRF file is corrupted or is not ASCII Braille.")

    if name.endswith(IMAGE_EXT):
        img = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(400, "The image is corrupted or unreadable.")
        return "image", img, data

    raise HTTPException(415, "Unsupported file type. Use JPG, PNG, WEBP, BMP or BRF.")