"""SQLite persistence for a local, single-user planner."""

import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import date, datetime
from math import isfinite
from pathlib import Path
from zoneinfo import ZoneInfo

DATABASE = Path(__file__).resolve().parent / "data" / "noesis.sqlite3"
INDIA = ZoneInfo("Asia/Kolkata")


class StorageError(Exception):
    """The requested operation could not be completed safely."""


@contextmanager
def _connection(path, *, write=False):
    try:
        with closing(sqlite3.connect(path)) as db:
            db.row_factory = sqlite3.Row
            with db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db
    except sqlite3.Error as error:
        raise StorageError(f"SQLite: {error}") from error


def _subject_fields(subject):
    exam = subject["exam_datetime"]
    if not isinstance(exam, datetime) or exam.utcoffset() is None:
        raise ValueError("An exam needs a date, time and timezone.")
    if not isinstance(subject["name"], str) or not subject["name"].strip():
        raise ValueError("A subject needs a name.")
    return {
        "name": subject["name"], "exam": exam.astimezone(INDIA).isoformat(),
        "difficulty": subject["difficulty"], "units": subject["units"],
    }


def _progress_fields(subject):
    fields = {}
    for field in ("hours_done", "hours_missed"):
        value = subject[field]
        if not isinstance(value, (int, float)) or not isfinite(value) or value < 0:
            raise ValueError(f"Invalid {field}.")
        fields[field] = value
    return fields


def _insert_subject(db, subject):
    progress = {field: subject.get(field, 0.0) for field in ("hours_done", "hours_missed")}
    fields = {**_subject_fields(subject), **_progress_fields(progress)}
    return db.execute(
        """INSERT INTO subjects (name, exam_datetime, difficulty, units, hours_done, hours_missed)
           VALUES (:name, :exam, :difficulty, :units, :hours_done, :hours_missed)""",
        fields,
    ).lastrowid


def _import_legacy(db, path):
    """Import the previous storage module's list format, within the setup transaction."""
    try:
        records = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return
    except (ValueError, OSError) as error:
        raise StorageError(f"Cannot read {path.name}. Check the legacy JSON and retry.") from error
    if not isinstance(records, list):
        raise StorageError(f"{path.name} must contain a JSON list of subjects.")
    for number, record in enumerate(records, 1):
        try:
            stamp = record["exam_datetime"]
            if not isinstance(stamp, str) or len(stamp) <= 10:
                raise ValueError("Expected an ISO date and time.")
            exam = datetime.fromisoformat(stamp)
            if exam.utcoffset() is None:
                exam = exam.replace(tzinfo=INDIA)
            _insert_subject(db, {**record, "exam_datetime": exam})
        except (KeyError, ValueError, TypeError, OverflowError, sqlite3.Error) as error:
            raise StorageError(f"Invalid subject {number} in {path.name}. Import rolled back.") from error


class Store:
    """Use one instance per CLI or interface session. Each operation closes its connection."""

    def __init__(self, path=DATABASE):
        self.path = Path(path).resolve()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(f"Cannot open data directory: {error}") from error
        with _connection(self.path, write=True) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                    raise StorageError("Unrecognised database. Choose a new Noesis database path.")
                self._initialise(db)
            elif version != 1:
                raise StorageError(f"Unsupported Noesis database version {version}.")
            self.revision = db.execute("SELECT revision FROM app_state WHERE id=1").fetchone()[0]

    def _initialise(self, db):
        db.execute("""CREATE TABLE subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL CHECK(length(trim(name)) > 0),
            exam_datetime TEXT NOT NULL,
            difficulty INTEGER NOT NULL CHECK(difficulty BETWEEN 1 AND 5),
            units INTEGER NOT NULL CHECK(units BETWEEN 1 AND 50),
            hours_done REAL NOT NULL CHECK(hours_done >= 0),
            hours_missed REAL NOT NULL CHECK(hours_missed >= 0)
        ) STRICT""")
        db.execute("""CREATE TABLE settings (
            id INTEGER PRIMARY KEY CHECK(id=1),
            hours_per_day REAL NOT NULL CHECK(hours_per_day BETWEEN 0.5 AND 24-sleep_hours-break_hours),
            sleep_hours REAL NOT NULL CHECK(sleep_hours BETWEEN 0 AND 12),
            break_hours REAL NOT NULL CHECK(break_hours BETWEEN 0 AND 8),
            buffer_hours REAL NOT NULL CHECK(buffer_hours BETWEEN 0 AND 24),
            tone TEXT NOT NULL CHECK(tone IN ('professional','casual','coach','hype','roast')),
            use_ai INTEGER NOT NULL CHECK(use_ai IN (0,1))
        ) STRICT""")
        db.execute("""CREATE TABLE app_state (
            id INTEGER PRIMARY KEY CHECK(id=1), last_logged TEXT, revision INTEGER NOT NULL
        ) STRICT""")
        db.execute("INSERT INTO app_state VALUES (1, NULL, 0)")
        _import_legacy(db, self.path.with_name("subjects.json"))
        db.execute("PRAGMA user_version=1")

    def load(self):
        """Read subjects, saved settings (None on first run), and last logged date together."""
        with _connection(self.path) as db:
            subjects = []
            for row in db.execute("SELECT * FROM subjects ORDER BY id"):
                subject = dict(row)
                subject["exam_datetime"] = datetime.fromisoformat(row["exam_datetime"]).astimezone(INDIA)
                subjects.append(subject)
            row = db.execute("SELECT * FROM settings WHERE id=1").fetchone()
            settings = None
            if row:
                settings = dict(row)
                del settings["id"]
                settings["use_ai"] = bool(settings["use_ai"])
            state = db.execute("SELECT last_logged, revision FROM app_state WHERE id=1").fetchone()
            self.revision = state["revision"]
            day = date.fromisoformat(state["last_logged"]) if state["last_logged"] else None
            return subjects, settings, day

    @contextmanager
    def _write(self):
        with _connection(self.path, write=True) as db:
            result = db.execute("UPDATE app_state SET revision=revision+1 WHERE id=1 AND revision=?",
                                (self.revision,))
            if result.rowcount != 1:
                raise StorageError("Another session saved changes. Reload and repeat this action.")
            yield db
        self.revision += 1

    def add_subject(self, subject):
        with self._write() as db:
            return _insert_subject(db, subject)

    def update_subject(self, subject):
        with self._write() as db:
            result = db.execute("""UPDATE subjects SET name=:name, exam_datetime=:exam,
                                difficulty=:difficulty, units=:units WHERE id=:id""",
                                {**_subject_fields(subject), "id": subject["id"]})
            if result.rowcount != 1:
                raise StorageError("Subject no longer exists.")

    def delete_subject(self, subject_id):
        with self._write() as db:
            if db.execute("DELETE FROM subjects WHERE id=?", (subject_id,)).rowcount != 1:
                raise StorageError("Subject no longer exists.")

    def save_settings(self, settings):
        with self._write() as db:
            db.execute("""INSERT OR REPLACE INTO settings
                (id, hours_per_day, sleep_hours, break_hours, buffer_hours, tone, use_ai)
                VALUES (1, :hours_per_day, :sleep_hours, :break_hours, :buffer_hours, :tone, :use_ai)""",
                settings)

    def save_progress(self, subjects, day):
        """Commit absolute progress totals and the repeat-log guard in one transaction."""
        if type(day) is not date:
            raise ValueError("The logged day must be a calendar date.")
        with self._write() as db:
            for subject in subjects:
                result = db.execute("""UPDATE subjects SET hours_done=:hours_done,
                                    hours_missed=:hours_missed WHERE id=:id""",
                                    {**_progress_fields(subject), "id": subject["id"]})
                if result.rowcount != 1:
                    raise StorageError("Cannot log progress for a missing subject.")
            db.execute("UPDATE app_state SET last_logged=? WHERE id=1", (day.isoformat(),))
