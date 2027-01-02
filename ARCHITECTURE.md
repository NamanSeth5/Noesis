# Noesis architecture

Noesis runs as a local, single-user Python terminal application. SQLite keeps the plan inputs and progress between launches. Python calculates the schedule and selects the facts to report. Gemini can reword the resulting message when the user enables it. The planned web batches are in [PROJECT_STATUS.md](PROJECT_STATUS.md).

## Runtime and ownership

| Module | Responsibility and callers |
| --- | --- |
| [main.py](main.py) | Entry point. Loads a consistent snapshot at each main-menu iteration, validates input and saves confirmed changes through `Store`. Calls the planner, message layer and AI settings helpers. |
| [planner.py](planner.py) | Defines India time, defaults and scheduling rules. `build_schedule` produces one snapshot for the UI. `record_session` is the operation that mutates a subject's progress. |
| [messages.py](messages.py) | Converts a schedule into facts, selects a headline and optional notes, and renders them in the chosen tone. `get_message` can call an injected rewriter or the Gemini adapter. |
| [ai.py](ai.py) | Loads dotenv configuration, reads `GEMINI_API_KEY` and optional `GEMINI_MODEL`, and calls the Google Gen AI SDK with a 12-second request timeout. Also exposes an explicit connection test in Settings. |
| [storage.py](storage.py) | Owns the SQLite schema, read-only legacy import, timestamp conversion and transactions. Uses Python's built-in `sqlite3` and accepts an explicit database path for isolated tests. |

## In-memory data

| Owner | Fields and meaning |
| --- | --- |
| Subjects in the CLI | List of dictionaries. Each subject has a permanent integer `id`, `name`, timezone-aware `exam_datetime`, integer `difficulty` (1–5), integer `units` (1–50), and cumulative `hours_done` and `hours_missed`. The CLI displays list positions and writes by ID. Names can repeat. |
| Planner settings | The first launch asks for the daily study budget. Defaults include 7 hours of sleep, 3 hours for meals and breaks, a 2-hour pre-exam buffer, professional tone and AI off. Later launches restore all six saved preferences. |
| Logging state | `last_logged` is initially `None`, then an India calendar date. Logging again that day prompts for confirmation even after a restart. |
| Result of `build_schedule` | `now`, per-exam `rows`, overall `score` and `status`, optional `triage` result, and today's `plan`. Plan entries refer to the original subject dictionary so logging updates the selected record. |

## From exam date to daily plan

1. The CLI combines a date and 24-hour start time in `ZoneInfo("Asia/Kolkata")`. The planner uses elapsed hours for deadlines and India calendar dates for days left. One `now` feeds the whole schedule.
2. Upcoming exams enter the calculation. Estimated work is `units × (1 + 0.5 × difficulty)` hours. Credited hours reduce the estimate to a minimum of zero. For each deadline, available hours are the smaller of the prorated daily study budget and prorated awake time less the exam buffer, floored at zero.
3. For each deadline, `check_feasibility` divides available hours by all remaining work due by that deadline. Exams at the same instant share the same denominator. The lowest defined score determines the overall status. At 1 or above it is on track, from 0.8 up to 1 it is tight, and below 0.8 triage activates. No outstanding work gives `None`.
4. Triage reduces one unit at a time from the lowest-priority eligible subject due by the tightest deadline. It stops when the remaining work fits or every eligible subject has reached its floor of 30% of units, rounded up, with at least one unit retained. The result contains revised counts and a separate post-cut score. The original rows and score still describe full coverage.
5. Today's allocation weights each subject by remaining work divided by remaining calendar days (minimum one day). It distributes six-minute blocks by weighted priority. Each block uses part of the daily budget and the shared capacity at its deadline and all later deadlines. A full deadline blocks further allocation to subjects due by then. Later subjects can use leftover time.
6. Logging recomputes today's plan and prompts for each entry. A completed entry increases `hours_done`. A missed entry increases `hours_missed` and leaves the work outstanding. Subsequent plans recalculate from those totals and the time left.

## From schedule to message

`main.show_plan` passes the same snapshot to `gather_facts` and to the numeric displays. `pick_situations` selects a headline such as on track, exam today, or triage. Missed hours and short gaps can add notes. Five tone dictionaries cover ten situations. Professional wording always uses templates.

For an enabled non-professional tone, `get_message` sends the professional template text and a tone instruction to Gemini. Subject names and plan figures in that text are part of the request. The reply is checked against the original numeric values, subject names and explicit task assignments such as “Signals 2h”. Missing configuration, an exception or a failed check selects the local tone template. The deterministic plan remains the source for displayed figures.

## SQLite storage

The default database is `data/noesis.sqlite3` beside the source tree, independent of the launch directory. Schema version 1 uses SQLite strict tables (SQLite 3.37 or newer). A future schema change can migrate `PRAGMA user_version`. An unsupported version stops startup.

| Table | Contents |
| --- | --- |
| `subjects` | Stable, non-reused integer ID, name, exam instant in ISO 8601 with the India offset, difficulty, units and two cumulative progress counters. Reads restore an aware `Asia/Kolkata` datetime. |
| `settings` | One row with the daily budget, sleep, breaks, buffer, tone and AI opt-in. Only these fields are bound to the insert. Provider credentials remain in the environment. |
| `app_state` | One row with the most recently logged India date and a revision number. Each committed change increments the revision. A writer using an older snapshot must reload. |

Each action opens a short-lived connection. A transaction commits the entire action or rolls it back, including the revision. A log updates all affected subjects and the repeat-log date together. Merely displaying a plan has no side effects. The app stores inputs and totals, then recalculates the schedule against the current time.

On schema creation, an adjacent `subjects.json` is imported in the same transaction. The supported legacy format is a JSON list of subject objects with a name, ISO exam datetime, difficulty and units. Missing progress counters default to zero. Timestamps without an offset are interpreted as India time, matching historical CLI entry. The original file is opened for reading only. A malformed file or invalid row aborts the import and permits retry. Successful initialization records version 1, so later startups cannot re-import deleted subjects.

The test suite covers fixed-time schedules, message fallbacks, SQLite operations, migration, rollback, concurrent editors and CLI restart recovery. It uses temporary databases, synthetic records and a mocked Gemini client. [Storage tests](tests/test_storage.py), [CLI tests](tests/test_cli_storage.py), [planner tests](tests/test_planner.py) and [message tests](tests/test_messages.py).
