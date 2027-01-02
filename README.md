# Noesis

Noesis is a terminal-based exam study planner. It saves subjects, preferences and completed or missed study hours locally in `data/noesis.sqlite3`. It works offline with the built-in message templates.

## Run the planner

From the project root on Windows, run `.\.venv\Scripts\python.exe main.py`. On the first launch, enter your daily study hours. Later launches open directly at the menu with your saved data. Each submitted change is saved immediately. The Settings menu controls optional Gemini wording.

SQLite comes with Python. No database server or additional package is required for Batch A. If you have a legacy `data/subjects.json`, leave it in place before the **first** launch with SQLite. Noesis imports the list into the new database and preserves the original file. An invalid import identifies the problem and can be retried after recovering a valid copy.

## Try restart recovery with disposable data

Open a fresh PowerShell window in the project folder. These commands start a copy containing only application code. The copy creates its own database.

```powershell
$python = (Resolve-Path '.\.venv\Scripts\python.exe').Path
$demo = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("noesis-demo-" + [guid]::NewGuid()))
Copy-Item -LiteralPath 'ai.py','main.py','messages.py','planner.py','storage.py' -Destination $demo.FullName
Set-Location -LiteralPath $demo.FullName
$env:PYTHON_DOTENV_DISABLED = '1'
$env:GEMINI_API_KEY = ''
$env:GOOGLE_API_KEY = ''
& $python -B main.py
```

1. Add two synthetic subjects with the same name and the same future exam date. Give both difficulty 2 and 8 units. Rename one through option 3.
2. Select a tone in Settings, show the plan, then use option 6 to mark one session done and the other missed.
3. Quit and run `& $python -B main.py` again in the same window. View subjects and Settings. Check both names, exam times, progress totals and the saved tone.
4. Try logging again and decline the repeat prompt. View subjects to check that neither total increased. Close the window when done. The disposable copy is in the temporary directory named above.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the schema and [PROJECT_STATUS.md](PROJECT_STATUS.md) for the four Phase 4 batches.
