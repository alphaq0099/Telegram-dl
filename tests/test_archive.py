import sqlite3
from pathlib import Path

from utils import archive


def _isolate_db(monkeypatch, tmp_path: Path) -> Path:
    db_path = tmp_path / "archive.db"
    monkeypatch.setattr(archive, "DB_PATH", str(db_path))
    if hasattr(archive, "_initialized"):
        monkeypatch.setattr(archive, "_initialized", False)
    return db_path


def test_init_db_enables_wal_mode(tmp_path, monkeypatch):
    db_path = _isolate_db(monkeypatch, tmp_path)
    archive.init_db()
    assert db_path.exists()

    with sqlite3.connect(str(db_path)) as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    assert mode.lower() == "wal"


def test_add_is_archived_and_delete_scoped_to_chat(tmp_path, monkeypatch):
    _isolate_db(monkeypatch, tmp_path)

    archive.add_to_archive(
        "100", 1, "shared.jpg", 1024, chat_name="Chat A", caption="a", media_type="photo"
    )
    archive.add_to_archive(
        "200", 1, "shared.jpg", 1024, chat_name="Chat B", caption="b", media_type="photo"
    )

    assert archive.is_archived("100", 1) is True
    assert archive.is_archived("200", 1) is True
    assert archive.is_archived("100", 2) is False

    # Deleting (100, 1) must NOT delete sibling (200, 1) with identical filename
    assert archive.delete_archive_record("100", 1) is True
    assert archive.is_archived("100", 1) is False
    assert archive.is_archived("200", 1) is True

    # Deleting a missing record returns False
    assert archive.delete_archive_record("100", 999) is False


def test_find_duplicate_entries_handles_commas_in_chat_name(tmp_path, monkeypatch):
    _isolate_db(monkeypatch, tmp_path)

    archive.add_to_archive(
        "-1001", 10, "dup.pdf", 4096, chat_name="News, Tech & AI", media_type="document"
    )
    archive.add_to_archive(
        "-1002", 20, "dup.pdf", 4096, chat_name="Docs, Books, Notes", media_type="document"
    )
    archive.add_to_archive(
        "-1003", 30, "unique.pdf", 2048, chat_name="Solo", media_type="document"
    )

    dups = archive.find_duplicate_entries()
    assert len(dups) == 1
    filename, file_size, items = dups[0]
    assert filename == "dup.pdf"
    assert file_size == 4096
    assert len(items) == 2

    by_chat = {item["chat_id"]: item for item in items}
    assert by_chat["-1001"]["chat_name"] == "News, Tech & AI"
    assert by_chat["-1001"]["message_id"] == 10
    assert by_chat["-1002"]["chat_name"] == "Docs, Books, Notes"
    assert by_chat["-1002"]["message_id"] == 20


def test_get_archived_in_range(tmp_path, monkeypatch):
    _isolate_db(monkeypatch, tmp_path)

    for mid in (1, 5, 10, 15, 20):
        archive.add_to_archive("chat1", mid, f"f_{mid}.jpg", 100 * mid, chat_name="C1")
    archive.add_to_archive("chat2", 10, "other.jpg", 999, chat_name="C2")

    rows = archive.get_archived_in_range("chat1", 5, 15)
    assert sorted(r["message_id"] for r in rows) == [5, 10, 15]
    assert all("filename" in r for r in rows)


def test_search_archive_and_distinct_chats(tmp_path, monkeypatch):
    _isolate_db(monkeypatch, tmp_path)

    archive.add_to_archive(
        "1", 1, "sunset.jpg", 500, chat_name="Photos", caption="golden hour", media_type="photo"
    )
    archive.add_to_archive(
        "2", 2, "clip.mp4", 5000, chat_name="Videos", caption="demo reel", media_type="video"
    )
    archive.add_to_archive(
        "1", 3, "mountain.jpg", 700, chat_name="Photos", caption="alpine", media_type="photo"
    )

    assert archive.get_distinct_chats() == ["Photos", "Videos"]

    text_hits = archive.search_archive("text", "golden")
    assert len(text_hits) == 1
    assert text_hits[0]["filename"] == "sunset.jpg"

    chat_hits = archive.search_archive("chat", "Videos")
    assert len(chat_hits) == 1
    assert chat_hits[0]["filename"] == "clip.mp4"

    type_hits = archive.search_archive("type", "photo")
    assert len(type_hits) == 2

    recent_hits = archive.search_archive("recent", limit=2)
    assert len(recent_hits) == 2

    all_hits = archive.search_archive("all")
    assert len(all_hits) == 3


def test_get_archive_stats(tmp_path, monkeypatch):
    _isolate_db(monkeypatch, tmp_path)

    archive.add_to_archive("1", 1, "a.jpg", 1000, chat_name="Alpha", media_type="photo")
    archive.add_to_archive("1", 2, "b.mp4", 3000, chat_name="Alpha", media_type="video")
    archive.add_to_archive("2", 3, "c.jpg", 2000, chat_name="Beta", media_type="photo")

    stats = archive.get_archive_stats()
    assert stats["total_files"] == 3
    assert stats["total_size"] == 6000
    assert stats["avg_size"] == 2000
    breakdown_counts = {mtype: count for mtype, count, _size in stats["media_breakdown"]}
    assert breakdown_counts["photo"] == 2
    assert breakdown_counts["video"] == 1
    assert len(stats["top_chats"]) == 2
    assert stats["largest_candidates"][0][0] == "b.mp4"
    assert stats["largest_candidates"][0][1] == 3000
