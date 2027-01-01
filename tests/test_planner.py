from datetime import datetime, timezone

from planner import IST, daily_plan, days_left, format_plan, hours_left

# A fixed "now" so the tests give the same answer every day: 10 Jan 2027, 12:00 India time.
NOW = datetime(2027, 1, 10, 12, 0, tzinfo=IST)


def exam(day, hour=9, minute=30):
    """Make an exam datetime in January 2027, India time."""
    return datetime(2027, 1, day, hour, minute, tzinfo=IST)


def subject(name, difficulty, exam_time):
    return {"name": name, "difficulty": difficulty, "units": 5, "exam_datetime": exam_time}


# ---------- days_left ----------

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


# ---------- hours_left ----------

def test_hours_left():
    assert hours_left(exam(10, 18, 0), NOW) == 6.0


def test_hours_left_negative_when_exam_has_passed():
    assert hours_left(exam(10, 9, 0), NOW) < 0


# ---------- daily_plan ----------

def test_plan_splits_the_daily_budget_by_difficulty():
    subjects = [subject("A", 4, exam(15)), subject("B", 2, exam(15))]
    plan = daily_plan(subjects, 3, NOW)
    assert [item["hours"] for item in plan] == [2.0, 1.0]


def test_plan_gives_more_time_to_closer_exam():
    subjects = [subject("Near", 3, exam(11)), subject("Far", 3, exam(16))]
    plan = daily_plan(subjects, 7, NOW)
    assert plan[0]["hours"] > plan[1]["hours"]


def test_plan_total_matches_budget():
    subjects = [subject("A", 4, exam(15)), subject("B", 3, exam(20)), subject("C", 5, exam(13))]
    plan = daily_plan(subjects, 6, NOW)
    assert abs(sum(item["hours"] for item in plan) - 6) < 0.2


def test_plan_skips_exams_that_have_passed():
    subjects = [subject("Done", 5, exam(9)), subject("Upcoming", 3, exam(15))]
    plan = daily_plan(subjects, 4, NOW)
    assert [item["name"] for item in plan] == ["Upcoming"]


def test_plan_includes_exam_later_today():
    plan = daily_plan([subject("Today", 3, exam(10, 18, 0))], 4, NOW)
    assert plan[0]["hours"] == 4.0


def test_plan_is_empty_with_no_subjects():
    assert daily_plan([], 4, NOW) == []


# ---------- format_plan ----------

def test_format_plan():
    plan = [
        {"name": "Signals", "hours": 2.0, "days_left": 5},
        {"name": "VLSI", "hours": 1.5, "days_left": 3},
    ]
    assert format_plan(plan) == "Today: Signals 2h, VLSI 1.5h"


def test_format_plan_when_empty():
    assert format_plan([]) == "No upcoming exams, nothing to plan."