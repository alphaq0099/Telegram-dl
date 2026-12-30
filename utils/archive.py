from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime
import os
import sqlite3

from utils.auth import PROJECT_ROOT

# Resolve the database path to the project root directory
DB_PATH = os.path.join(PROJECT_ROOT, "archive.db")

_initialized = False
_initialized_path = None


@contextmanager
def _get_connection():
    """Opens a SQLite connection configured with WAL mode and Row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    """Initializes the SQLite archive database and creates the archive table."""
    global _initialized, _initialized_path

    if _initialized and _initialized_path == DB_PATH and os.path.exists(DB_PATH):
        return

    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    with _get_connection() as conn:
        cursor = conn.cursor()

        # Create the archive table with metadata columns
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS archive (
                chat_id TEXT,
                message_id INTEGER,
                filename TEXT,
                file_size INTEGER,
                downloaded_at TEXT,
                chat_name TEXT,
                caption TEXT,
                media_type TEXT,
                PRIMARY KEY (chat_id, message_id)
            )
            """
        )

        # Dynamically alter table for older databases
        for col_name, col_type in (
            ("chat_name", "TEXT"),
            ("caption", "TEXT"),
            ("media_type", "TEXT"),
        ):
            try:
                cursor.execute(f"ALTER TABLE archive ADD COLUMN {col_name} {col_type}")
            except sqlite3.OperationalError:
                # Column already exists
                pass

    _initialized = True
    _initialized_path = DB_PATH


def is_archived(chat_id: str, message_id: int) -> bool:
    """Checks if a message media has already been downloaded and archived."""
    init_db()
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT 1 FROM archive WHERE chat_id = ? AND message_id = ?",
            (str(chat_id), message_id),
        )
        return cursor.fetchone() is not None


def add_to_archive(
    chat_id: str,
    message_id: int,
    filename: str,
    file_size: int,
    chat_name: str = "",
    caption: str = "",
    media_type: str = "",
):
    """Adds a downloaded message media record with rich metadata to the archive database."""
    init_db()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with _get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO archive
                (chat_id, message_id, filename, file_size, downloaded_at, chat_name, caption, media_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(chat_id),
                    message_id,
                    filename,
                    file_size,
                    now_str,
                    chat_name,
                    caption,
                    media_type,
                ),
            )
    except Exception as e:
        print(f"\n⚠️ [DATABASE WARNING] Failed to archive download: {str(e)}")


def delete_archive_record(chat_id: str, message_id: int) -> bool:
    """Deletes a specific record from the archive database. Returns True if a row was deleted."""
    init_db()
    with _get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM archive WHERE chat_id = ? AND message_id = ?",
            (str(chat_id), message_id),
        )
        return cursor.rowcount > 0


def get_archived_in_range(
    chat_id: str, start_msg_id: int, end_msg_id: int
) -> list[dict]:
    """Returns archived entries for a chat within [start_msg_id, end_msg_id]."""
    init_db()
    low = min(start_msg_id, end_msg_id)
    high = max(start_msg_id, end_msg_id)
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT message_id, filename
            FROM archive
            WHERE chat_id = ? AND message_id BETWEEN ? AND ?
            ORDER BY message_id ASC
            """,
            (str(chat_id), low, high),
        ).fetchall()
    return [
        {"message_id": row["message_id"], "filename": row["filename"]}
        for row in rows
    ]


def find_duplicate_entries() -> list[tuple[str, int, list[dict]]]:
    """
    Finds duplicate archive entries sharing the same (filename, file_size).
    Grouped in Python without comma-delimited group_concat.
    """
    init_db()
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT filename, file_size, chat_id, chat_name, message_id
            FROM archive
            WHERE (filename, file_size) IN (
                SELECT filename, file_size
                FROM archive
                WHERE filename IS NOT NULL AND filename != '' AND file_size > 0
                GROUP BY filename, file_size
                HAVING COUNT(*) > 1
            )
            ORDER BY file_size DESC, filename ASC, message_id ASC
            """
        ).fetchall()

    grouped: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for row in rows:
        key = (row["filename"], row["file_size"])
        grouped[key].append(
            {
                "chat_id": row["chat_id"],
                "chat_name": row["chat_name"] or row["chat_id"],
                "message_id": row["message_id"],
            }
        )

    return [
        (filename, file_size, entries)
        for (filename, file_size), entries in grouped.items()
    ]


def search_archive(
    mode: str, value=None, limit: int | None = None
) -> list[dict]:
    """
    Searches the archive database.
    Supported modes: "text", "chat", "type", "recent", "all".
    """
    init_db()
    query = "SELECT * FROM archive"
    params: list = []

    if mode == "text":
        term = f"%{value or ''}%"
        query += " WHERE filename LIKE ? OR caption LIKE ? OR chat_name LIKE ?"
        params.extend([term, term, term])
        query += " ORDER BY downloaded_at DESC, message_id DESC"
    elif mode == "chat":
        query += " WHERE chat_name = ? OR chat_id = ?"
        chat_val = "" if value is None else str(value)
        params.extend([chat_val, chat_val])
        query += " ORDER BY downloaded_at DESC, message_id DESC"
    elif mode == "type":
        query += " WHERE LOWER(media_type) = LOWER(?)"
        params.append("" if value is None else str(value))
        query += " ORDER BY downloaded_at DESC, message_id DESC"
    elif mode == "recent":
        query += " ORDER BY downloaded_at DESC, message_id DESC"
    elif mode == "all":
        query += " ORDER BY downloaded_at DESC, message_id DESC"
    else:
        raise ValueError(f"Unsupported search mode: {mode}")

    if limit is not None and limit > 0:
        query += " LIMIT ?"
        params.append(int(limit))

    with _get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


def get_distinct_chats() -> list[str]:
    """Returns a sorted list of distinct chat names (falling back to chat_id)."""
    init_db()
    with _get_connection() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT COALESCE(NULLIF(chat_name, ''), chat_id) AS chat_label
            FROM archive
            ORDER BY chat_label ASC
            """
        ).fetchall()
    return [row["chat_label"] for row in rows if row["chat_label"] is not None]


def get_archive_stats() -> dict:
    """Computes summary statistics across the archive database."""
    init_db()
    with _get_connection() as conn:
        totals = conn.execute(
            """
            SELECT COUNT(*) AS total_files,
                   COALESCE(SUM(file_size), 0) AS total_size,
                   COALESCE(AVG(file_size), 0) AS avg_size
            FROM archive
            """
        ).fetchone()

        media_rows = conn.execute(
            """
            SELECT COALESCE(NULLIF(media_type, ''), 'unknown') AS mtype,
                   COUNT(*) AS cnt,
                   COALESCE(SUM(file_size), 0) AS sz
            FROM archive
            GROUP BY mtype
            ORDER BY cnt DESC
            """
        ).fetchall()

        top_chat_rows = conn.execute(
            """
            SELECT COALESCE(NULLIF(chat_name, ''), chat_id) AS cname,
                   COUNT(*) AS cnt,
                   COALESCE(SUM(file_size), 0) AS sz
            FROM archive
            GROUP BY cname
            ORDER BY sz DESC, cnt DESC
            LIMIT 10
            """
        ).fetchall()

        largest_rows = conn.execute(
            """
            SELECT filename, file_size, COALESCE(NULLIF(chat_name, ''), chat_id) AS chat_name, chat_id
            FROM archive
            WHERE file_size IS NOT NULL
            ORDER BY file_size DESC
            LIMIT 10
            """
        ).fetchall()

    return {
        "total_files": int(totals["total_files"] or 0),
        "total_size": int(totals["total_size"] or 0),
        "avg_size": float(totals["avg_size"] or 0.0),
        "media_breakdown": [
            (row["mtype"], int(row["cnt"]), int(row["sz"])) for row in media_rows
        ],
        "top_chats": [
            (row["cname"], int(row["cnt"]), int(row["sz"])) for row in top_chat_rows
        ],
        "largest_candidates": [
            (row["filename"], int(row["file_size"]), row["chat_name"], row["chat_id"])
            for row in largest_rows
        ],
    }
