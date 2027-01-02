from datetime import datetime
from math import ceil, floor
from zoneinfo import ZoneInfo

# Always use India time, never the computer's own clock setting.
IST = ZoneInfo("Asia/Kolkata")

DEFAULT_SETTINGS = {
    "hours_per_day": 6.0,   # study hours the user wants to do per day
    "sleep_hours": 7.0,     # sleep per day
    "break_hours": 3.0,     # meals, breaks, travel, etc. per day
    "buffer_hours": 2.0,    # hours kept free right before each exam
    "tone": "professional", # how Noesis words its messages (see messages.py)
    "use_ai": False,        # True = let the AI reword messages (needs an API key)
}

ON_TRACK_AT = 1.0           # score at or above this: everything fits
TRIAGE_BELOW = 0.8          # score below this: switch to triage mode
MIN_COVERAGE_PERCENT = 30   # triage never cuts a subject below this share of its units


# ---------------------------------------------------------------
# Time and countdown (Step 12)
# ---------------------------------------------------------------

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


def format_countdown(exam_time, now=None):
    """Return the time left as text, for example '4d 21h 30m'."""
    if now is None:
        now = get_now()
    seconds = (exam_time - now).total_seconds()
    if seconds <= 0:
        return "exam time has passed"
    total_minutes = int(seconds // 60)
    days, rest = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(rest, 60)
    return f"{days}d {hours}h {minutes}m"


# ---------------------------------------------------------------
# Available study hours (Step 13)
# ---------------------------------------------------------------

def awake_hours_per_day(settings):
    """Hours in a day that are not sleep or meals/breaks."""
    return 24 - settings["sleep_hours"] - settings["break_hours"]


def available_hours(exam_time, settings, now=None):
    """Study hours realistically available between now and the exam.

    Start with the hours left, remove sleep, meals/breaks and the buffer before
    the exam, and never go above what the daily study limit allows.
    """
    total = hours_left(exam_time, now)
    if total <= 0:
        return 0.0
    awake = total * awake_hours_per_day(settings) / 24
    free = awake - settings["buffer_hours"]
    budget = settings["hours_per_day"] * total / 24
    return max(0.0, min(free, budget))


# ---------------------------------------------------------------
# How much work a subject needs (Step 15)
# ---------------------------------------------------------------

def hours_per_unit(difficulty):
    """Estimated study hours for one unit: 1.5h at difficulty 1 up to 3.5h at difficulty 5."""
    return 1 + 0.5 * difficulty


def needed_hours(subject):
    """Estimated total study hours for the whole subject."""
    return subject["units"] * hours_per_unit(subject["difficulty"])


def done_hours(subject):
    """Hours of study already completed."""
    return subject.get("hours_done", 0.0)


def remaining_hours(subject):
    """Hours of study still to do (never below zero)."""
    return max(0.0, needed_hours(subject) - done_hours(subject))


def remaining_for_units(subject, kept_units):
    """Hours still to do if only kept_units units of the subject are studied."""
    return max(0.0, kept_units * hours_per_unit(subject["difficulty"]) - done_hours(subject))


# ---------------------------------------------------------------
# Done / missed tracking (Step 16)
# ---------------------------------------------------------------

def record_session(subject, hours, done):
    """Record a planned session as done or missed.

    Done hours reduce the work still to do. Missed hours are not credited, so
    they stay in the remaining work and are spread over the days that are left
    the next time the plan is calculated.
    """
    if done:
        subject["hours_done"] = done_hours(subject) + hours
    else:
        subject["hours_missed"] = subject.get("hours_missed", 0.0) + hours


# ---------------------------------------------------------------
# Items: the common shape used by feasibility, triage and the plan
# ---------------------------------------------------------------

def upcoming_subjects(subjects, now):
    """Subjects whose exam has not started yet."""
    return [s for s in subjects if hours_left(s["exam_datetime"], now) > 0]


def make_item(subject, need):
    """Describe one subject as a small dictionary with the work still needed."""
    return {
        "subject": subject,
        "name": subject["name"],
        "exam_datetime": subject["exam_datetime"],
        "need": need,
        "units": subject["units"],
        "kept_units": subject["units"],
    }


def make_items(subjects, now):
    """Items for every upcoming exam using all the remaining work."""
    return [make_item(s, remaining_hours(s)) for s in upcoming_subjects(subjects, now)]


# ---------------------------------------------------------------
# Feasibility (Step 15 and Step 17)
# ---------------------------------------------------------------

def check_feasibility(items, settings, now):
    """Compare work needed with time available, exam by exam.

    For each exam, everything that must be finished on or before that exam is
    added up, because the study time before it is shared. This also handles two
    exams on the same day correctly.
    score = available hours / cumulative hours needed. 1.0 means it just fits.
    """
    rows = []
    for item in items:
        cumulative = sum(
            other["need"]
            for other in items
            if other["exam_datetime"] <= item["exam_datetime"]
        )
        available = available_hours(item["exam_datetime"], settings, now)
        score = None if cumulative <= 0 else available / cumulative
        rows.append({
            "name": item["name"],
            "exam_datetime": item["exam_datetime"],
            "need": item["need"],
            "cumulative_need": cumulative,
            "available": available,
            "score": score,
        })
    return rows


def overall_score(rows):
    """The worst (lowest) score of all exams, or None if there is nothing left to study."""
    scores = [row["score"] for row in rows if row["score"] is not None]
    return min(scores) if scores else None


def feasibility_status(score):
    """Turn a score into one of: nothing_to_do, on_track, tight, triage."""
    if score is None:
        return "nothing_to_do"
    if score >= ON_TRACK_AT:
        return "on_track"
    if score >= TRIAGE_BELOW:
        return "tight"
    return "triage"


# ---------------------------------------------------------------
# Priority and the daily split (Step 14)
# ---------------------------------------------------------------

def study_days(exam_time, now):
    """Days left to study, never less than 1 (this avoids dividing by zero on exam day)."""
    return max(days_left(exam_time, now), 1)


def priority_score(item, now):
    """Hours of work still needed per remaining day. Higher means more urgent.

    Harder subjects need more hours, and closer exams have fewer days, so both
    push the score up. Missed sessions raise it too, because the work is still there.
    """
    return item["need"] / study_days(item["exam_datetime"], now)


def daily_plan(items, hours_per_day, now=None, *, settings=None):
    """Share tenths of an hour by priority, respecting every cumulative deadline."""
    if now is None:
        now = get_now()

    active = [
        item for item in items
        if item["need"] > 0 and hours_left(item["exam_datetime"], now) > 0
    ]
    if settings is None:
        settings = {**DEFAULT_SETTINGS, "hours_per_day": hours_per_day}

    # Round caps down; allow for binary noise such as 1.5 - 1.4.
    def tenths(hours):
        return floor(hours * 10 + 1e-9)

    capacity = {
        deadline: tenths(available_hours(deadline, settings, now))
        for deadline in {item["exam_datetime"] for item in active}
    }
    weights = [priority_score(item, now) for item in active]
    limits = [tenths(item["need"]) for item in active]
    assigned = [0] * len(active)
    for _ in range(tenths(hours_per_day)):
        # A task uses one slot at its own deadline and at every later deadline.
        blocked_until = max((d for d, slots in capacity.items() if slots == 0), default=None)
        eligible = [i for i, item in enumerate(active) if assigned[i] < limits[i]
                    and (blocked_until is None or item["exam_datetime"] > blocked_until)]
        if not eligible:
            break
        # The next slot goes to the most under-represented subject by priority.
        chosen = max(eligible, key=lambda i: weights[i] / (assigned[i] + 0.5))
        assigned[chosen] += 1
        for deadline in capacity:
            if active[chosen]["exam_datetime"] <= deadline:
                capacity[deadline] -= 1

    plan = []
    for item, slots in zip(active, assigned):
        if slots == 0:
            continue
        plan.append({
            "subject": item.get("subject"),
            "name": item["name"],
            "days_left": days_left(item["exam_datetime"], now),
            "hours": slots / 10,
        })
    plan.sort(key=lambda entry: entry["hours"], reverse=True)
    return plan


def format_plan(plan):
    """Turn a plan into one line such as 'Today: Signals 2h, VLSI 1.5h'."""
    if not plan:
        return "Nothing planned for today."
    parts = [f"{entry['name']} {entry['hours']:g}h" for entry in plan]
    return "Today: " + ", ".join(parts)


# ---------------------------------------------------------------
# Triage mode (Step 18)
# ---------------------------------------------------------------

def min_units(subject):
    """The fewest units triage will leave in a subject."""
    return max(1, ceil(subject["units"] * MIN_COVERAGE_PERCENT / 100))


def triage(subjects, settings, now=None):
    """Cut units, least urgent subject first, until the work fits the time available.

    Only subjects with an exam on or before the tightest exam are cut, because
    cutting a later subject would not free up any time before that exam.
    """
    if now is None:
        now = get_now()

    active = upcoming_subjects(subjects, now)
    kept = [s["units"] for s in active]

    while True:
        items = []
        for subject, units in zip(active, kept):
            item = make_item(subject, remaining_for_units(subject, units))
            item["kept_units"] = units
            items.append(item)

        rows = check_feasibility(items, settings, now)
        score = overall_score(rows)
        if score is None or score >= ON_TRACK_AT:
            break

        worst = min(
            (i for i in range(len(rows)) if rows[i]["score"] is not None),
            key=lambda i: rows[i]["score"],
        )
        candidates = [
            i for i in range(len(active))
            if items[i]["exam_datetime"] <= items[worst]["exam_datetime"]
            and kept[i] > min_units(active[i])
            and items[i]["need"] > 0
        ]
        if not candidates:
            break

        victim = min(candidates, key=lambda i: priority_score(items[i], now))
        kept[victim] -= 1

    return {
        "items": items,
        "rows": rows,
        "score": score,
        "fits": score is None or score >= ON_TRACK_AT,
    }


# ---------------------------------------------------------------
# Edge cases (Step 17)
# ---------------------------------------------------------------

def edge_case_notes(subjects, now=None):
    """Plain-language warnings for tricky situations."""
    if now is None:
        now = get_now()

    notes = []
    names_by_day = {}
    for subject in subjects:
        name = subject["name"]
        if hours_left(subject["exam_datetime"], now) <= 0:
            notes.append(f"{name}: the exam time has passed, so it is left out of the plan.")
            continue

        days = days_left(subject["exam_datetime"], now)
        if days == 0:
            notes.append(f"{name}: the exam is today. Only quick, high-yield revision is realistic.")
        elif days == 1:
            notes.append(f"{name}: the exam is tomorrow. Focus on the highest-yield topics and protect your sleep.")

        exam_day = subject["exam_datetime"].astimezone(IST).date()
        names_by_day.setdefault(exam_day, []).append(name)

    for exam_day, names in names_by_day.items():
        if len(names) > 1:
            joined = " and ".join(names)
            day_text = exam_day.strftime("%d %b %Y")
            notes.append(f"{joined} are on the same day ({day_text}). The study time before them is shared, so they are planned together.")
    return notes


# ---------------------------------------------------------------
# Everything together
# ---------------------------------------------------------------

def build_schedule(subjects, settings, now=None):
    """Work out feasibility, triage (if needed) and today's plan in one go."""
    if now is None:
        now = get_now()

    items = make_items(subjects, now)
    rows = check_feasibility(items, settings, now)
    score = overall_score(rows)
    status = feasibility_status(score)

    triage_result = None
    plan_items = items
    if status == "triage":
        triage_result = triage(subjects, settings, now)
        plan_items = triage_result["items"]

    return {
        "now": now,
        "rows": rows,
        "score": score,
        "status": status,
        "triage": triage_result,
        "plan": daily_plan(plan_items, settings["hours_per_day"], now, settings=settings),
    }
