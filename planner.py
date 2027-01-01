from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def get_now():
    """Return the current date and time in India."""
    return datetime.now(IST)


def hours_left(exam_time, now=None):
    """Return the hours remaining until exam_time (negative if it has passed)."""
    if now is None:
        now = get_now()
    return (exam_time - now).total_seconds() / 3600


def days_left(exam_time, now=None):
    """Return calendar days from today to the exam day (0 = exam is today)."""
    if now is None:
        now = get_now()
    exam_day = exam_time.astimezone(IST).date()
    today = now.astimezone(IST).date()
    return (exam_day - today).days


def daily_plan(subjects, hours_per_day, now=None):
    """Split today's study hours across subjects with upcoming exams.

    Harder subjects and closer exams get a bigger share.
    Returns a list of dictionaries with name, days_left and hours.
    """
    if now is None:
        now = get_now()

    upcoming = []
    for subject in subjects:
        if hours_left(subject["exam_datetime"], now) > 0:
            upcoming.append(subject)

    if not upcoming:
        return []

    weights = []
    for subject in upcoming:
        days = max(days_left(subject["exam_datetime"], now), 1)
        weights.append(subject["difficulty"] / days)

    total_weight = sum(weights)

    plan = []
    for subject, weight in zip(upcoming, weights):
        plan.append({
            "name": subject["name"],
            "days_left": days_left(subject["exam_datetime"], now),
            "hours": round(hours_per_day * weight / total_weight, 1),
        })
    return plan


def format_plan(plan):
    """Turn a plan into one line such as 'Today: Signals 2h, VLSI 1.5h'."""
    if not plan:
        return "No upcoming exams, nothing to plan."
    parts = [f"{item['name']} {item['hours']:g}h" for item in plan]
    return "Today: " + ", ".join(parts)