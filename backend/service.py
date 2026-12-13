
import os
import uuid

from . import db
from .errors import HTTPException
from .pipeline import run_brf_pipeline, run_image_pipeline
from .schemas import ProcessResponse
from .validation import read_and_validate

db.init()


def process_document(data: bytes, filename: str) -> ProcessResponse:
    kind, payload, raw = read_and_validate(data, filename)

    result = run_brf_pipeline(payload) if kind == "brf" else run_image_pipeline(payload)

    ext = os.path.splitext(filename or "")[1].lower() or (
        ".brf" if kind == "brf" else ".png"
    )

    path = os.path.join(db.ORIG_DIR, f"{uuid.uuid4().hex}{ext}")

    with open(path, "wb") as f:
        f.write(raw)

    db.add(filename or "document", path, result)

    return result


def history():
    return db.list_items()


def history_item(item_id: int) -> ProcessResponse:
    row = db.get(item_id)

    if not row:
        raise HTTPException(404, "Record not found.")

    return ProcessResponse.model_validate_json(row["result_json"])


def delete_history(item_id: int):
    if not db.delete(item_id):
        raise HTTPException(404, "Record not found.")
