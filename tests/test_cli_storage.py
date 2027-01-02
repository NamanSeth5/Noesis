from datetime import datetime

import main
import planner
from storage import Store


def test_cli_saves_each_action_and_restores_after_restart(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "data" / "noesis.sqlite3"
    now = datetime(2030, 4, 1, 10, tzinfo=planner.IST)
    monkeypatch.setattr(main, "get_now", lambda: now)
    monkeypatch.setattr(planner, "get_now", lambda: now)

    def run(*answers):
        replies = iter(answers)
        monkeypatch.setattr("builtins.input", lambda _: next(replies))
        main.main(path)
        assert list(replies) == []
        return capsys.readouterr().out

    run("6", "1", "Sample", "15-04-2030", "09:30", "2", "8",
        "1", "Sample", "15-04-2030", "09:30", "2", "8",
        "3", "1", "1", "Renamed", "7", "5", "2", "1", "4", "8",
        "5", "6", "y", "n", "8")
    before = Store(path).load()
    rows, settings, day = before
    assert [s["name"] for s in rows] == ["Renamed", "Sample"]
    assert [(s["hours_done"], s["hours_missed"]) for s in rows] == [(2, 0), (0, 2)]
    assert (settings["tone"], settings["hours_per_day"], day) == ("casual", 4, now.date())
    # A fresh CLI starts at the menu. Declining a second log keeps both totals.
    output = run("2", "5", "6", "n", "7", "7", "8", "8")
    assert "RENAMED" in output and "No GEMINI_API_KEY" in output
    assert Store(path).load() == before
    run("4", "1", "y", "8")
    assert Store(path).load()[0] == rows[1:]


def test_triage_renders_fully_credited_work(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    now = datetime(2030, 4, 1, 10, tzinfo=planner.IST)
    monkeypatch.setattr(planner, "get_now", lambda: now)
    subject = {"name": "Demo", "exam_datetime": now.replace(hour=11), "difficulty": 1,
               "units": 2, "hours_done": 1.5}
    main.show_plan([subject], planner.DEFAULT_SETTINGS)
    output = capsys.readouterr().out
    assert "already cover all retained units" in output
    assert "Nothing to study today" in output
