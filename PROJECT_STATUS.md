# Noesis project status

**Phase 4, Batch A is implemented.** The terminal now restores edited subjects, exam times, settings, completed and missed hours, and the repeat-log date from SQLite. Step 24 is the next development step.

The baseline audit at `85aa2b4` passed 90 tests and reproduced the loss of CLI state across restarts. **Batch A passed all 109 tests**, including the 90 original tests and 19 new cases. The final run used synthetic subjects, temporary databases and a temporary working copy. The runner recorded zero network attempts and zero dotenv file accesses. Gemini was mocked. Live provider connectivity and deployment remain unverified.

## Phases 0–3

| Roadmap steps | Finding | Evidence and limits |
| --- | --- | --- |
| 1–3 · Environment and repository | Partly verifiable | Python ran the tests. A local virtual environment, Git history, README and GitHub origin named Noesis are present. The roadmap uses the earlier name study-planner. The original print exercise, IDE extension/run and account setup cannot be confirmed from the tree. |
| 4–5 · Python and dates | Learning activities unverified | Dictionaries, loops, functions and datetime arithmetic appear throughout the app. The repository does not establish completion of exercises. |
| 6 · Project structure | Implemented | Separate entry point, planner and storage modules, a working local virtual environment and pinned [requirements.txt](requirements.txt). |
| 7–9 · Input and subject management | Implemented in CLI | `ask_for_subject`, the input helpers and the menu implement multiple subjects, future exam validation, range checks, editing and confirmed deletion. Daily study hours are shared settings. [main.py](main.py) |
| 10–11 · Days left and plan | Implemented and tested | India calendar-day calculations and the subject/hour plan are separate functions. `show_plan` displays them. [planner.py](planner.py), [planner tests](tests/test_planner.py) |
| 12–15 · Clock, capacity, priority and feasibility | Implemented and tested | Aware deadlines, sleep/break/buffer estimates, remaining work per day and cumulative feasibility feed `build_schedule`. Daily allocations respect shared deadlines and the study budget. [planner.py](planner.py) |
| 16 · Done and missed work | Implemented and persisted | A log saves all progress totals and the logging date together. Missed work remains in the next calculation. [main.py](main.py), [CLI tests](tests/test_cli_storage.py) |
| 17 · Timing edge cases | Implemented for subject planning | Tests cover tomorrow, today, shared deadlines, zero capacity and overload. [Planner tests](tests/test_planner.py) |
| 18 · Triage | Partial | Triage chooses which subject loses a unit and how many units remain. It has no topic identities or relevance data to choose *which* units are most important. `print_triage` explicitly defers that selection. [planner.py](planner.py), [main.py](main.py) |
| 19–20 · Tones and templates | Implemented and tested | Five selectable tones, previews and templates consume facts from the schedule. The preference survives a restart. [messages.py](messages.py), [CLI tests](tests/test_cli_storage.py) |
| 21 · Situational messages | Implemented and tested | On-track, missed-work, short-gap and low-feasibility cases are covered. Tight wording now reports the shortfall. [Message tests](tests/test_messages.py) |
| 22 · AI wording | Optional integration implemented | Gemini rewrites a professional template for other tones on opt-in. Missing keys, rejected replies and request failures have template fallbacks. Mocked tests cover the adapter and error path. The suite makes no live service claim. [ai.py](ai.py), [message tests](tests/test_messages.py) |

## Phase 4 and later

| Phase and steps | Repository status |
| --- | --- |
| 4 · Batch A · 23 | **Implemented.** SQLite storage, safe first-run JSON migration and CLI restart recovery. [Storage tests](tests/test_storage.py), [CLI tests](tests/test_cli_storage.py) |
| 4 · Batch B · 24–25 | **Pending.** Streamlit interface, navigation and settings. Planned pages are Dashboard, Subjects, Study Planner, Progress and Settings. |
| 4 · Batch C · 26–27 | **Pending.** Dashboard, exam countdowns, study-plan table and progress visualisation. |
| 4 · Batch D · 28–29 | **Pending.** Responsive design, web session management and cross-page integration testing on phone and laptop. |
| 5 · 30–33 | **Partial release groundwork.** README includes CLI setup and a restart walkthrough. Screenshots, deployment, device checks and a release tag are outstanding. |
| 6–8 · 34–54 | **Pending.** Uploads, document extraction/OCR, source locations, past-question analysis, topic scoring and editable results. |
| 9–11 · 55–73 | **Pending.** Topic-level scheduling, adaptive revision, mock tests, resource search, exports, reminders, accounts and mobile installation. Current scheduling is at subject level. |
| 12 · 74–79 | **Partial AI failure handling.** A request timeout, error handling and fallback wording exist for Step 74. Application-level retries, file caching, usage tracking, privacy documentation and real-paper evaluation remain open. |
| 13 · 80–84 | **No deliverables found in the repository.** Demo, résumé metrics, interview materials and portfolio description are outstanding or external. |

## Batch A audit follow-up

| Baseline finding | Change and verification |
| --- | --- |
| Saving a real subject could truncate the old JSON file when encoding its datetime. | SQLite stores an offset-aware ISO timestamp. The legacy file is read-only. Tests verify rollback on a bad row, a clean retry, and byte-for-byte preservation of the original. |
| A one-hour deadline could have zero available time and still get a 1.5-hour task. | Daily planning now consumes capacity in six-minute blocks across shared deadlines. Tests verify zero allocation inside the buffer and that unused time can go to a later subject. |
| Rendering fully credited triage work raised a formatting error. | The terminal and message layer can display an empty plan after triage. A CLI regression test exercises this path. |
| Tight messages claimed the estimate fit. AI wording could swap explicitly assigned subject hours. | All five tones acknowledge the shortfall. A swapped task allocation falls back to the local template. Tests use a fake rewriter. |
| Progress and the repeat-log guard disappeared on restart. | Both commit together. The restart test covers duplicate names, rename, a completed and a missed task, and declining a repeat log. A stale concurrent editor must reload before writing. |

## Remaining limits

SQLite holds one local user's records in a file on disk. Progress is cumulative per subject with one last-logged date. A user can explicitly confirm an additional same-day log. Dated task history, accounts and a shared deployment require separate design decisions. The legacy reader supports the previous module's subject-list format. Unrecoverable or incomplete JSON requires recovery from a valid copy.

Batch B can reuse the storage API and planner without changing either for the five planned pages. Keep theme and typography choices in one interface configuration when design work begins. The existing schema can add saved appearance preferences through a later versioned migration.

See the [manual restart check](README.md#try-restart-recovery-with-disposable-data) for a walkthrough with synthetic subjects.
