from datetime import datetime, timedelta, timezone

import pytest

from planner import (
    IST,
    build_schedule,
    available_hours,
    check_feasibility,
    daily_plan,
    days_left,
    edge_case_notes,
    feasibility_status,
    format_countdown,
    format_plan,
    get_now,
    hours_left,
    make_items,
    needed_hours,
    overall_score,
    priority_score,
    record_session,
    remaining_hours,
    triage,
)

# A fixed "now" so the tests give the same answer every day: 10 Jan 2027, 12:00 India time.
NOW = datetime(2027, 1, 10, 12, 0, tzinfo=IST)

SETTINGS = {
    "hours_per_day": 6.0,
    "sleep_hours": 7.0,
    "break_hours": 3.0,
    "buffer_hours": 2.0,
}


def exam(day, hour=9, minute=30):
    """Make an exam datetime in January 2027, India time."""
    return datetime(2027, 1, day, hour, minute, tzinfo=IST)


def subject(name, difficulty, units, exam_time, done=0.0):
    return {
        "name": name,
        "difficulty": difficulty,
        "units": units,
        "exam_datetime": exam_time,
        "hours_done": done,
        "hours_missed": 0.0,
    }


def item(name, need, exam_time):
    return {"name": name, "exam_datetime": exam_time, "need": need}


# ---------- time and countdown (Step 12) ----------

def test_now_is_india_time():
    assert get_now().utcoffset() == timedelta(hours=5, minutes=30)


def test_days_left_future_exam():
    assert days_left(exam(15), NOW) == 5


def test_days_left_exam_later_today_is_zero():
    assert days_left(exam(10, 18, 0), NOW) == 0


def test_days_left_counts_calendar_days_not_24_hour_blocks():
    late_night = datetime(2027, 1, 10, 23, 0, tzinfo=IST)
    assert days_left(exam(11, 9, 0), late_night) == 1


def test_days_left_past_exam_is_negative():
    assert days_left(exam(9), NOW) == -1


def test_days_left_uses_india_date_for_other_timezones():
    # 20:00 UTC on 10 Jan is 01:30 IST on 11 Jan, so it is 1 day away.
    utc_exam = datetime(2027, 1, 10, 20, 0, tzinfo=timezone.utc)
    assert days_left(utc_exam, NOW) == 1


def test_hours_left():
    assert hours_left(exam(10, 18, 0), NOW) == 6.0


def test_hours_left_negative_when_exam_has_passed():
    assert hours_left(exam(10, 9, 0), NOW) < 0


def test_format_countdown():
    assert format_countdown(exam(15, 9, 30), NOW) == "4d 21h 30m"


def test_format_countdown_when_passed():
    assert format_countdown(exam(9), NOW) == "exam time has passed"


# ---------- available hours (Step 13) ----------

def test_available_hours_limited_by_daily_study_budget():
    # 48 hours left: awake 28h, minus 2h buffer = 26h, but 6h/day allows only 12h.
    assert available_hours(exam(12, 12, 0), SETTINGS, NOW) == 12.0


def test_available_hours_short_exam():
    # 10 hours left: the daily budget allows 2.5h.
    assert available_hours(exam(10, 22, 0), SETTINGS, NOW) == 2.5


def test_available_hours_buffer_can_be_the_limit():
    # 24 hours left, 14h/day budget: awake 14h minus 2h buffer = 12h is the limit.
    settings = {**SETTINGS, "hours_per_day": 14.0}
    assert available_hours(exam(11, 12, 0), settings, NOW) == 12.0


def test_available_hours_never_negative():
    # 3 hours left: the 2h buffer takes more than the awake time.
    assert available_hours(exam(10, 15, 0), SETTINGS, NOW) == 0.0


def test_available_hours_zero_for_past_exam():
    assert available_hours(exam(9), SETTINGS, NOW) == 0.0


# ---------- needed hours (Step 15) ----------

def test_needed_hours_from_units_and_difficulty():
    assert needed_hours(subject("A", 4, 5, exam(15))) == 15.0


def test_remaining_hours_after_some_study():
    assert remaining_hours(subject("A", 4, 5, exam(15), done=6.0)) == 9.0


def test_remaining_hours_never_negative():
    assert remaining_hours(subject("A", 4, 5, exam(15), done=50.0)) == 0.0


# ---------- feasibility (Step 15 and Step 17) ----------

def test_feasibility_score_single_exam():
    rows = check_feasibility([item("A", 15, exam(12, 12, 0))], SETTINGS, NOW)
    assert rows[0]["available"] == 12.0
    assert rows[0]["score"] == pytest.approx(0.8)


def test_feasibility_shares_time_between_exams_on_the_same_day():
    items = [item("A", 6, exam(15)), item("B", 9, exam(15))]
    rows = check_feasibility(items, SETTINGS, NOW)
    assert rows[0]["cumulative_need"] == 15
    assert rows[1]["cumulative_need"] == 15


def test_feasibility_later_exam_includes_earlier_work():
    items = [item("Early", 5, exam(12, 12, 0)), item("Late", 10, exam(20))]
    rows = check_feasibility(items, SETTINGS, NOW)
    assert rows[0]["cumulative_need"] == 5
    assert rows[1]["cumulative_need"] == 15


def test_overall_score_is_the_worst_exam():
    items = [item("Early", 30, exam(11, 12, 0)), item("Late", 1, exam(25))]
    rows = check_feasibility(items, SETTINGS, NOW)
    assert overall_score(rows) == min(rows[0]["score"], rows[1]["score"])
    assert overall_score(rows) == rows[0]["score"]


def test_nothing_left_to_study_gives_no_score():
    rows = check_feasibility([item("Done", 0, exam(15))], SETTINGS, NOW)
    assert rows[0]["score"] is None
    assert overall_score(rows) is None
    assert feasibility_status(None) == "nothing_to_do"


def test_no_time_available_gives_zero_score_not_a_crash():
    rows = check_feasibility([item("A", 10, exam(10, 15, 0))], SETTINGS, NOW)
    assert rows[0]["available"] == 0.0
    assert rows[0]["score"] == 0.0


def test_feasibility_status_levels():
    assert feasibility_status(1.0) == "on_track"
    assert feasibility_status(0.85) == "tight"
    assert feasibility_status(0.5) == "triage"


# ---------- priority and daily plan (Step 14 and Step 16) ----------

def test_priority_score_is_hours_per_remaining_day():
    assert priority_score(item("A", 12, exam(15)), NOW) == pytest.approx(2.4)


def test_priority_score_on_exam_day_does_not_divide_by_zero():
    assert priority_score(item("A", 4, exam(10, 18, 0)), NOW) == 4.0


def test_plan_splits_the_daily_budget_by_priority():
    items = [item("A", 12, exam(15)), item("B", 6, exam(15))]
    plan = daily_plan(items, 3, NOW)
    assert [entry["hours"] for entry in plan] == [2.0, 1.0]


def test_plan_uses_the_whole_budget_when_there_is_enough_work():
    items = [item("A", 30, exam(15)), item("B", 20, exam(15))]
    plan = daily_plan(items, 5, NOW)
    assert sum(entry["hours"] for entry in plan) == pytest.approx(5.0)


def test_plan_never_gives_more_than_the_work_left():
    plan = daily_plan([item("Almost done", 0.5, exam(15))], 6, NOW)
    assert plan[0]["hours"] == 0.5


def test_plan_gives_more_time_to_closer_exam():
    items = [item("Near", 10, exam(11)), item("Far", 10, exam(20))]
    plan = daily_plan(items, 6, NOW)
    assert plan[0]["name"] == "Near"
    assert plan[0]["hours"] > plan[1]["hours"]


def test_plan_skips_finished_subjects_and_past_exams():
    items = [
        item("Finished", 0, exam(15)),
        item("Past", 5, exam(9)),
        item("Upcoming", 5, exam(15)),
    ]
    plan = daily_plan(items, 4, NOW)
    assert [entry["name"] for entry in plan] == ["Upcoming"]


def test_plan_is_empty_with_no_items():
    assert daily_plan([], 4, NOW) == []


def test_missed_hours_raise_tomorrows_share():
    a = subject("A", 3, 4, exam(15))   # 10 hours of work
    b = subject("B", 3, 4, exam(15))   # 10 hours of work
    before = daily_plan(make_items([a, b], NOW), 4, NOW)
    assert before[0]["hours"] == before[1]["hours"]

    record_session(a, 2.0, done=True)
    record_session(b, 2.0, done=False)
    after = daily_plan(make_items([a, b], NOW), 4, NOW)
    hours = {entry["name"]: entry["hours"] for entry in after}
    assert hours["B"] > hours["A"]


def test_record_session_done_reduces_remaining_work():
    a = subject("A", 4, 5, exam(15))
    record_session(a, 3.0, done=True)
    assert remaining_hours(a) == 12.0


def test_record_session_missed_keeps_remaining_work():
    a = subject("A", 4, 5, exam(15))
    record_session(a, 3.0, done=False)
    assert remaining_hours(a) == 15.0
    assert a["hours_missed"] == 3.0


# ---------- format_plan ----------

def test_format_plan():
    plan = [
        {"name": "Signals", "hours": 2.0, "days_left": 5},
        {"name": "VLSI", "hours": 1.5, "days_left": 3},
    ]
    assert format_plan(plan) == "Today: Signals 2h, VLSI 1.5h"


def test_format_plan_when_empty():
    assert format_plan([]) == "Nothing planned for today."


# ---------- triage (Step 18) ----------

def test_triage_cuts_least_urgent_subject_first_until_it_fits():
    subjects = [
        subject("A", 3, 4, exam(13, 12, 0)),    # 10 hours of work
        subject("B", 3, 10, exam(13, 12, 0)),   # 25 hours of work
    ]
    result = triage(subjects, SETTINGS, NOW)
    kept = {entry["name"]: entry["kept_units"] for entry in result["items"]}
    assert kept == {"A": 2, "B": 5}
    assert result["fits"] is True


def test_triage_stops_at_minimum_coverage_when_it_cannot_fit():
    subjects = [subject("Huge", 5, 10, exam(11, 9, 30))]
    result = triage(subjects, SETTINGS, NOW)
    assert result["items"][0]["kept_units"] == 3     # 30% of 10 units
    assert result["fits"] is False


def test_triage_leaves_everything_alone_when_it_already_fits():
    subjects = [subject("Easy", 2, 3, exam(20))]
    result = triage(subjects, SETTINGS, NOW)
    assert result["items"][0]["kept_units"] == 3
    assert result["fits"] is True


def test_triage_only_cuts_subjects_that_matter_for_the_tight_exam():
    subjects = [
        subject("Tomorrow", 5, 10, exam(11, 9, 30)),
        subject("Next month", 3, 10, exam(31)),
    ]
    result = triage(subjects, SETTINGS, NOW)
    kept = {entry["name"]: entry["kept_units"] for entry in result["items"]}
    assert kept["Next month"] == 10


# ---------- whole schedule ----------

def test_schedule_on_track():
    schedule = build_schedule([subject("Easy", 2, 3, exam(20))], SETTINGS, NOW)
    assert schedule["status"] == "on_track"
    assert schedule["triage"] is None
    assert len(schedule["plan"]) == 1


def test_schedule_switches_to_triage_when_time_is_too_short():
    schedule = build_schedule([subject("Huge", 5, 10, exam(11, 9, 30))], SETTINGS, NOW)
    assert schedule["status"] == "triage"
    assert schedule["triage"] is not None
    assert len(schedule["plan"]) == 1


def test_no_task_inside_exam_buffer():
    schedule = build_schedule([subject("Soon", 1, 1, NOW + timedelta(hours=1))], SETTINGS, NOW)
    assert schedule["rows"][0]["available"] == 0
    assert schedule["plan"] == []


def test_shared_deadline_caps_total_and_leaves_time_for_later_exam():
    soon = NOW + timedelta(hours=4)
    subjects = [subject("Early A", 2, 6, soon), subject("Early B", 2, 6, soon),
                subject("Later", 3, 5, exam(15))]
    plan = build_schedule(subjects, SETTINGS, NOW)["plan"]
    early_hours = sum(row["hours"] for row in plan if row["name"].startswith("Early"))
    assert 0 < early_hours <= available_hours(soon, SETTINGS, NOW)
    assert sum(row["hours"] for row in plan) == pytest.approx(SETTINGS["hours_per_day"])
    assert all(row["hours"] > 0 for row in plan)


def test_independent_rounding_cannot_exceed_daily_budget():
    items = [item(str(n), 10, exam(15)) for n in range(6)]
    assert sum(p["hours"] for p in daily_plan(items, 1, NOW)) == pytest.approx(1)


def test_schedule_with_no_subjects():
    schedule = build_schedule([], SETTINGS, NOW)
    assert schedule["status"] == "nothing_to_do"
    assert schedule["plan"] == []


def test_schedule_with_only_past_exams():
    schedule = build_schedule([subject("Old", 3, 4, exam(9))], SETTINGS, NOW)
    assert schedule["rows"] == []
    assert schedule["plan"] == []


# ---------- edge case notes (Step 17) ----------

def test_note_for_exam_tomorrow():
    notes = edge_case_notes([subject("A", 3, 4, exam(11))], NOW)
    assert any("tomorrow" in note for note in notes)


def test_note_for_exam_today():
    notes = edge_case_notes([subject("A", 3, 4, exam(10, 18, 0))], NOW)
    assert any("today" in note for note in notes)


def test_note_for_two_exams_on_the_same_day():
    subjects = [subject("A", 3, 4, exam(15, 9, 30)), subject("B", 3, 4, exam(15, 14, 0))]
    notes = edge_case_notes(subjects, NOW)
    assert any("same day" in note for note in notes)


def test_note_for_exam_that_has_passed():
    notes = edge_case_notes([subject("A", 3, 4, exam(9))], NOW)
    assert any("passed" in note for note in notes)


def test_no_notes_for_a_calm_schedule():
    assert edge_case_notes([subject("A", 3, 4, exam(20))], NOW) == []
