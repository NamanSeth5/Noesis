import json
import sqlite3
from datetime import date, datetime, timedelta, timezone

import pytest

from planner import DEFAULT_SETTINGS, IST
from storage import Store, StorageError


def sample(name="Synthetic"):
    return {
        "name": name, "exam_datetime": datetime(2030, 4, 1, 21, 45, tzinfo=timezone.utc),
        "difficulty": 2, "units": 8, "hours_done": 1.5, "hours_missed": 0.5,
    }


def test_restart_preserves_ids_time_settings_and_progress(tmp_path):
    path = tmp_path / "data" / "noesis.sqlite3"
    store = Store(path)
    assert store.load() == ([], None, None)
    first = store.add_subject(sample())
    second = store.add_subject(sample())
    settings = dict(DEFAULT_SETTINGS, hours_per_day=4.5, sleep_hours=8, break_hours=2,
                    buffer_hours=1, tone="coach", use_ai=True)
    store.save_settings({**settings, "GEMINI_API_KEY": "synthetic-secret"})
    subjects, _, _ = store.load()
    subjects[0]["name"] = "Renamed"
    store.update_subject(subjects[0])
    subjects[0]["hours_done"] += 1
    subjects[1]["hours_missed"] += 1
    day = date(2030, 3, 30)
    store.save_progress(subjects, day)
    reopened = Store(path)
    rows, stored_settings, logged = reopened.load()
    assert [row["id"] for row in rows] == [first, second]
    assert rows == subjects
    assert rows[0]["exam_datetime"] == sample()["exam_datetime"]
    assert rows[0]["exam_datetime"].tzinfo == IST
    assert rows[0]["exam_datetime"].day == 2
    assert stored_settings == settings and stored_settings["use_ai"] is True
    assert logged == day
    assert b"synthetic-secret" not in path.read_bytes()
    reopened.delete_subject(second)
    assert reopened.add_subject(sample()) > second
    assert reopened.load()[0][0] == rows[0]


def test_progress_and_date_roll_back_on_failure(tmp_path):
    store = Store(tmp_path / "test.sqlite3")
    store.add_subject(sample())
    subjects, _, _ = store.load()
    subjects[0]["hours_done"] = 10
    with pytest.raises(StorageError, match="missing subject"):
        store.save_progress([subjects[0], {**subjects[0], "id": 42}], date.today())
    rows, _, day = store.load()
    assert rows[0]["hours_done"] == 1.5 and day is None


def test_edit_preserves_progress_and_reloads_new_exam_in_india_time(tmp_path):
    store = Store(tmp_path / "test.sqlite3")
    subject_id = store.add_subject(sample())
    later = datetime(2031, 2, 3, 14, 30, tzinfo=timezone(timedelta(hours=-4)))
    store.update_subject(dict(sample(), id=subject_id, exam_datetime=later, difficulty=4,
                              units=15, hours_done=0))
    row = store.load()[0][0]
    assert row["id"] == subject_id and row["exam_datetime"] == later
    assert (row["difficulty"], row["units"], row["hours_done"]) == (4, 15, 1.5)


def test_invalid_progress_cannot_partially_commit(tmp_path):
    store = Store(tmp_path / "test.sqlite3")
    store.add_subject(sample())
    store.add_subject(sample())
    rows, _, _ = store.load()
    with pytest.raises(ValueError, match="hours_missed"):
        store.save_progress([dict(rows[0], hours_done=12), dict(rows[1], hours_missed=float("inf"))],
                            date(2030, 1, 2))
    assert store.load() == (rows, None, None)


def test_rejects_stale_writes_and_updates_after_reload(tmp_path):
    path = tmp_path / "planner.sqlite3"
    first, second = Store(path), Store(path)
    first.add_subject(sample())
    with pytest.raises(StorageError, match="Another session"):
        second.add_subject(sample())
    assert len(second.load()[0]) == 1
    second.add_subject(sample())
    assert len(first.load()[0]) == 2


def test_failed_setting_or_naive_timestamp_preserves_data(tmp_path):
    store = Store(tmp_path / "test.sqlite3")
    store.save_settings(DEFAULT_SETTINGS)
    with pytest.raises(StorageError):
        store.save_settings(dict(DEFAULT_SETTINGS, hours_per_day=23))
    with pytest.raises(ValueError, match="timezone"):
        store.add_subject(dict(sample(), exam_datetime=datetime(2030, 1, 2)))
    assert store.load() == ([], DEFAULT_SETTINGS, None)


def legacy_row():
    return {"name": "Same name", "exam_datetime": "2030-01-05T09:30:00",
            "difficulty": 2, "units": 4}


def test_migration_is_read_only_and_runs_once(tmp_path):
    path = tmp_path / "planner.sqlite3"
    legacy = tmp_path / "subjects.json"
    encoded = json.dumps([legacy_row(), dict(legacy_row(), exam_datetime="2030-01-05T04:00:00Z",
                                             hours_done=2.5, hours_missed=1)]).encode("utf-8-sig")
    legacy.write_bytes(encoded)
    store = Store(path)
    rows, _, _ = store.load()
    assert rows[0]["id"] != rows[1]["id"]
    assert rows[0]["exam_datetime"] == rows[1]["exam_datetime"]
    assert rows[0]["exam_datetime"].utcoffset() == timedelta(hours=5, minutes=30)
    assert rows[0]["hours_done"] == rows[0]["hours_missed"] == 0
    assert (rows[1]["hours_done"], rows[1]["hours_missed"]) == (2.5, 1)
    store.delete_subject(rows[0]["id"])
    assert Store(path).load()[0] == rows[1:]
    assert legacy.read_bytes() == encoded


@pytest.mark.parametrize("invalid", [
    "{", "{}", json.dumps([legacy_row(), dict(legacy_row(), units=0)]),
    json.dumps([legacy_row(), dict(legacy_row(), exam_datetime="bad")]),
])
def test_bad_import_is_atomic_and_retryable(tmp_path, invalid):
    legacy = tmp_path / "subjects.json"
    legacy.write_bytes(invalid.encode())
    path = tmp_path / "planner.sqlite3"
    with pytest.raises(StorageError):
        Store(path)
    assert legacy.read_bytes() == invalid.encode()
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 0
        assert not db.execute("SELECT name FROM sqlite_master").fetchall()
    db.close()
    legacy.write_text(json.dumps([legacy_row()]), encoding="utf-8")
    assert len(Store(path).load()[0]) == 1


def test_future_schema_is_left_intact(tmp_path):
    path = tmp_path / "planner.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA user_version=2")
    db.close()
    with pytest.raises(StorageError, match="version 2"):
        Store(path)
