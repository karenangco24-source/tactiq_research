
import datetime
import os
import sqlite3
from contextlib import closing

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STORAGE_DIR = os.path.join(BASE_DIR, "storage")
DB_PATH = os.path.join(STORAGE_DIR, "history_v2.db")
ORIG_DIR = os.path.join(STORAGE_DIR, "originals")


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init():
    os.makedirs(ORIG_DIR, exist_ok=True)

    with closing(_conn()) as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS history(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT,
                created_at TEXT,
                original_path TEXT,
                result_json TEXT,
                preview TEXT,
                total_cells INTEGER,
                red_cells INTEGER
            )
        """)
        c.commit()


def add(filename, original_path, result) -> int:
    with closing(_conn()) as c:
        cur = c.execute(
            """
            INSERT INTO history(
                filename,
                created_at,
                original_path,
                result_json,
                preview,
                total_cells,
                red_cells
            )
            VALUES(?,?,?,?,?,?,?)
            """,
            (
                filename,
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                original_path,
                result.model_dump_json(),
                result.translated_text[:120].replace("\n", " "),
                result.total_cells,
                result.red_cells
            )
        )

        c.commit()
        return cur.lastrowid


def list_items():
    with closing(_conn()) as c:
        rows = c.execute(
            """
            SELECT
                id,
                filename,
                created_at,
                preview,
                total_cells,
                red_cells
            FROM history
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(r) for r in rows]


def get(item_id):
    with closing(_conn()) as c:
        return c.execute(
            "SELECT * FROM history WHERE id=?",
            (item_id,)
        ).fetchone()


def delete(item_id) -> bool:
    row = get(item_id)

    if not row:
        return False

    with closing(_conn()) as c:
        c.execute(
            "DELETE FROM history WHERE id=?",
            (item_id,)
        )
        c.commit()

    try:
        if row["original_path"] and os.path.exists(row["original_path"]):
            os.remove(row["original_path"])
    except OSError:
        pass

    return True
