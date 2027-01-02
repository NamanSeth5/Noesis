# Developing Noesis

Noesis is a Python exam planner. The terminal is the current application entry point. Read [ARCHITECTURE.md](ARCHITECTURE.md) for the runtime and [PROJECT_STATUS.md](PROJECT_STATUS.md) for verified behavior, known issues and the Phase 4 proposal.

## Working from the roadmap

- Use the original phase and step numbers from [ROADMAP.md](ROADMAP.md) in change descriptions. Its prompt-style paragraphs describe future work. Follow the user's requested scope for each change.
- Verify a feature through its caller and observable behavior before marking it complete. Record whether evidence comes from code inspection, an automated test, a manual run or a live service check.
- Keep the architecture document descriptive. Record proposals and outstanding work in the status document until they are implemented.

## Running the project

Run commands from the repository root. With the existing Windows virtual environment, start the interactive CLI with the first command and run the offline tests with the second.

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest -q tests
```

For a new environment, use `python -m venv .venv`, then `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. On systems with an activated environment, `python main.py` and `python -m pytest -q tests` use that environment's interpreter.

## Code boundaries

- Put study-hour arithmetic, feasibility, triage and priority in `planner.py`. Pass timezone-aware exam times. Reuse `IST`, `get_now` and the existing optional `now` parameter so one schedule uses a consistent clock.
- Use `build_schedule` for the plan and `record_session` for progress updates. Keep CLI input and printing in `main.py`. A future web entry point should consume the same functions and present the same results.
- Keep facts and tone templates in `messages.py` and the provider call in `ai.py`. Render numeric task rows from planner output. Keep local templates usable offline and preserve the existing AI opt-in behavior.
- Route persistence and type conversion through `storage.Store`. Use the stable subject ID for writes. Keep each action transactional, load before editing, and reload after a stale write. Test with aware datetimes, edited subjects, settings and accumulated progress.
- For later web batches, keep navigation and appearance configuration in the interface layer. Centralise theme presets and typography when those decisions are made. Use an explicit schema migration when a new saved preference is required.
- Keep API keys in the environment or the ignored local `.env`. Use synthetic subjects in tests, examples and screenshots. Keep personal records under the ignored `data/` directory.

## Verification

- Run every smoke test with a newly created temporary directory as the process working directory. Copy only the required source and tests into it. Use synthetic records and point every persistent path, including the subject store, test caches and any future database, into that directory. Check resolved paths before exercising writes or cleanup.
- Start the smoke runner with an environment that excludes credentials. Disable dotenv loading before importing `main` or `ai`, and keep the real project `.env` and `data/` outside the test copy. Disable or mock Gemini, including the Settings connection test. Block outbound connections so an unexpected call fails locally.
- For scheduling changes, extend [planner tests](tests/test_planner.py) with a fixed India time. Check the relevant boundary such as midnight, an exam later today, a shared deadline or zero work after triage.
- For message changes, use the injectable `rewriter` and the patterns in [message tests](tests/test_messages.py). Check both the displayed facts and the fallback on a rejected or failed rewrite.
- For persistence changes, use a temporary data location. Exercise a write, a fresh load and a repeated log through the application flow. Verify that a failed save leaves the previous state readable.
- For web changes, verify the same subject and settings produce the same schedule in both interfaces at a fixed instant. Exercise refresh and repeated submission before marking progress tracking complete.
