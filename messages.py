import re

from planner import IST, days_left, format_countdown, upcoming_subjects

# ---------------------------------------------------------------
# Step 19: the tone options
# The chosen tone is stored in settings["tone"] (see DEFAULT_SETTINGS in planner.py),
# and is saved with the other planner settings.
# ---------------------------------------------------------------

DEFAULT_TONE = "professional"

TONES = {
    "professional": "Professional: calm, clear and businesslike",
    "casual": "Casual: a friend who keeps it real (\"you're cooked, bro, but no worries\")",
    "coach": "Strict coach: firm, direct, no excuses",
    "hype": "Hype man: loud, energetic and encouraging",
    "roast": "Roast me: playful teasing, never cruel",
}

SHORT_GAP_WINDOW_DAYS = 14   # only warn about short gaps between exams in the next two weeks

SITUATIONS = [
    "no_subjects", "all_passed", "nothing_to_do", "cooked", "triage",
    "exam_today", "tight", "on_track", "missed", "short_gap",
]


# ---------------------------------------------------------------
# Step 20: message templates, one set per tone
# Placeholders in {braces} are filled with real numbers from the plan.
# The tone only changes the wording, never the numbers.
# ---------------------------------------------------------------

TEMPLATES = {
    "professional": {
        "no_subjects": "No subjects have been added yet. Add a subject with its exam date to generate a plan.",
        "all_passed": "All of your exams have already started or finished. Add a new subject or update an exam date to plan further.",
        "nothing_to_do": "All estimated study work is complete. Use the remaining time for light revision and rest.",
        "cooked": "The plan does not fit the time available. Before {tight_name}, you need about {need_h} hours of study but have about {avail_h} hours (score {score}). Even after cutting to the essentials ({cuts}), it remains very tight. Prioritise high-yield topics, protect your sleep, and start with {focus_name} today.",
        "triage": "Time is short. Before {tight_name}, you need about {need_h} hours and have about {avail_h} (score {score}). Cover only the essentials ({cuts}). Start with {focus_name} for {focus_hours} hours today. Today's plan: {plan_text}.",
        "exam_today": "{next_name} is today. Limit yourself to quick, high-yield revision and keep yourself rested. Today's plan: {plan_text}.",
        "tight": "Available time falls short of the estimated work (score {score}). Today: {plan_text}.",
        "on_track": "You are on track (score {score}). Today's plan: {plan_text}. Keep to it and your estimated work will fit in the time you have.",
        "missed": "You have {missed_text} hours of missed study. They have been added back and are spread across the remaining days.",
        "short_gap": "{gap_a} and {gap_b} have {gap_text} between them, so plan the preparation for both together.",
    },
    "casual": {
        "no_subjects": "Nothing here yet! Add a subject and its exam date and I'll sort out a plan for you.",
        "all_passed": "Looks like all your exams are already done or underway. Add a new one and we'll plan again.",
        "nothing_to_do": "You've got everything covered on paper. Do some light revision, then actually rest.",
        "cooked": "Okay, real talk: you're cooked, bro. Before {tight_name} you need about {need_h} hours but you've only got about {avail_h} (score {score}). No worries though, we can still save marks by covering only {cuts}. Start with {focus_name} today.",
        "triage": "Heads up, time's tight. Before {tight_name} you need about {need_h} hours and you've got about {avail_h} (score {score}). No stress, just cut it down to the essentials ({cuts}). Today: {plan_text}.",
        "exam_today": "{next_name} is today, you've got this. Just quick, high-yield revision and stay calm. Today: {plan_text}.",
        "tight": "You're a little short on time (score {score}). Start here today: {plan_text}.",
        "on_track": "You're on track (score {score}), nice! Today: {plan_text}. Just keep it steady.",
        "missed": "You missed {missed_text} hours so far. No drama, I've spread them across the days you have left.",
        "short_gap": "Heads up: {gap_a} and {gap_b} have {gap_text} between them. Plan for both together.",
    },
    "coach": {
        "no_subjects": "No subjects. No plan. Add your subjects and exam dates now.",
        "all_passed": "Those exams are behind you. Add the next one and get back to work.",
        "nothing_to_do": "The planned work is done. Good. Revise lightly, sleep properly, and stay sharp.",
        "cooked": "This is serious. Before {tight_name} you need about {need_h} hours and you have about {avail_h} (score {score}). No excuses now: cover only {cuts}, protect your sleep, and start {focus_name} today.",
        "triage": "Time is short. Before {tight_name} you need about {need_h} hours and you have about {avail_h} (score {score}). Cut to the essentials ({cuts}) and execute: {plan_text}.",
        "exam_today": "{next_name} is today. Quick, high-yield revision only. Stay calm and finish strong. Plan: {plan_text}.",
        "tight": "The work needs more time than you have (score {score}). Do this today: {plan_text}.",
        "on_track": "You are on track (score {score}). Do not relax. Execute today's plan: {plan_text}.",
        "missed": "You missed {missed_text} hours. That time does not vanish; it has been added back across your remaining days. Do not miss again.",
        "short_gap": "{gap_a} and {gap_b} have {gap_text} between them. Prepare for both together and use every hour.",
    },
    "hype": {
        "no_subjects": "Blank slate! Add your subjects and exam dates and let's build a plan!",
        "all_passed": "Those exams are done! Add the next challenge and let's go again!",
        "nothing_to_do": "All done! Everything planned is complete! Light revision, rest, and walk in confident!",
        "cooked": "Okay, this is the hard one: before {tight_name} you need about {need_h} hours and you have about {avail_h} (score {score}). But we fight smart! Cover only {cuts}, start with {focus_name}, and squeeze every mark you can!",
        "triage": "Time is short, but you can still win this! Before {tight_name} you need about {need_h} hours and you have about {avail_h} (score {score}). Focus on the essentials ({cuts}) and crush {plan_text}!",
        "exam_today": "{next_name} is TODAY! Quick, high-yield revision, deep breath, you are ready. Today: {plan_text}!",
        "tight": "Time is short (score {score})! Make today's session count: {plan_text}!",
        "on_track": "You are ON TRACK (score {score})! Today's mission: {plan_text}. Keep the streak going!",
        "missed": "You missed {missed_text} hours, but that's not the end! I've spread them over your remaining days. Let's catch up!",
        "short_gap": "{gap_a} and {gap_b} with {gap_text} between them! Tight, but doable. Prepare for both together!",
    },
    "roast": {
        "no_subjects": "No subjects added. Bold strategy, planning to pass on vibes alone. Add a subject and exam date.",
        "all_passed": "Every exam is already done or underway. Add a new one, or enjoy the silence.",
        "nothing_to_do": "Everything is done. Suspiciously productive. Revise lightly, sleep, and try not to overthink it.",
        "cooked": "You are so cooked. Before {tight_name} you need about {need_h} hours and have about {avail_h} (score {score}). Future you is not thrilled with past you. Still, cover only {cuts}, start with {focus_name}, and save what marks you can.",
        "triage": "Time is running out. Before {tight_name} you need about {need_h} hours and you have about {avail_h} (score {score}). Cut to the essentials ({cuts}) and put the phone down. Today: {plan_text}.",
        "exam_today": "{next_name} is today. Whatever you didn't learn yesterday isn't happening now. Quick high-yield revision only. Today: {plan_text}.",
        "tight": "You're short on study time (score {score}). Those 'five more minutes' add up. Today: {plan_text}.",
        "on_track": "You're on track (score {score}). Don't let it go to your head. Today: {plan_text}.",
        "missed": "You skipped {missed_text} hours. Bold move. I've added them back across your remaining days, so they're still yours to do.",
        "short_gap": "{gap_a} and {gap_b} with {gap_text} between them. Whoever made that timetable was not thinking of you. Prepare for both together.",
    },
}

# Example numbers used only to preview a tone in the settings menu.
PREVIEW_FACTS = {
    "tight_name": "Signals", "need_h": "22.0", "avail_h": "14.0", "score": "0.64",
    "cuts": "Signals 6 of 10 units", "focus_name": "Signals", "focus_hours": "3",
    "plan_text": "Signals 3h, VLSI 1.5h", "next_name": "Signals", "next_in": "1d 4h 10m",
    "missed_text": "2", "gap_a": "Signals", "gap_b": "VLSI", "gap_text": "one free day",
}


def preview_message(tone):
    """A sample message in the given tone, using made-up numbers."""
    return TEMPLATES[tone]["cooked"].format(**PREVIEW_FACTS)


# ---------------------------------------------------------------
# Step 21: turn the schedule into facts and pick the situations
# ---------------------------------------------------------------

def find_short_gap(upcoming, now):
    """Find two exams on different days with at most one free day between them.

    Exams on the same day are not reported here, because the plan already shows a
    separate note for them.
    """
    for first, second in zip(upcoming, upcoming[1:]):
        if days_left(first["exam_datetime"], now) > SHORT_GAP_WINDOW_DAYS:
            break
        first_day = first["exam_datetime"].astimezone(IST).date()
        second_day = second["exam_datetime"].astimezone(IST).date()
        free_days = (second_day - first_day).days - 1
        if 0 <= free_days <= 1:
            return first["name"], second["name"], free_days
    return None


def gather_facts(subjects, schedule):
    """Collect every number and name a message might need. The same keys are always present."""
    now = schedule["now"]
    plan = schedule["plan"]
    upcoming = sorted(upcoming_subjects(subjects, now), key=lambda s: s["exam_datetime"])

    scored = [row for row in schedule["rows"] if row["score"] is not None]
    tightest = min(scored, key=lambda row: row["score"]) if scored else None

    fits_after_triage = None
    cuts = ""
    if schedule["triage"] is not None:
        fits_after_triage = schedule["triage"]["fits"]
        cut_items = [i for i in schedule["triage"]["items"] if i["kept_units"] < i["units"]]
        cuts = ", ".join(f"{i['name']} {i['kept_units']} of {i['units']} units" for i in cut_items)
    if not cuts:
        cuts = "the highest-yield parts of each subject"

    missed_total = sum(s.get("hours_missed", 0.0) for s in subjects)
    gap = find_short_gap(upcoming, now)

    return {
        # values used to choose the situation
        "status": schedule["status"],
        "has_subjects": bool(subjects),
        "has_upcoming": bool(upcoming),
        "fits_after_triage": fits_after_triage,
        "exam_today": bool(upcoming) and days_left(upcoming[0]["exam_datetime"], now) == 0,
        "missed_total": missed_total,
        "has_gap": gap is not None,
        "names": [s["name"] for s in upcoming],
        # values that go into the sentences
        "score": "n/a" if schedule["score"] is None else f"{schedule['score']:.2f}",
        "tight_name": tightest["name"] if tightest else "",
        "need_h": f"{tightest['cumulative_need']:.1f}" if tightest else "0",
        "avail_h": f"{tightest['available']:.1f}" if tightest else "0",
        "cuts": cuts,
        "focus_name": plan[0]["name"] if plan else "",
        "focus_hours": f"{plan[0]['hours']:g}" if plan else "0",
        "plan_text": ", ".join(f"{p['name']} {p['hours']:g}h" for p in plan),
        "next_name": upcoming[0]["name"] if upcoming else "",
        "next_in": format_countdown(upcoming[0]["exam_datetime"], now) if upcoming else "",
        "missed_text": f"{round(missed_total, 1):g}",
        "gap_a": gap[0] if gap else "",
        "gap_b": gap[1] if gap else "",
        "gap_text": ("one free day" if gap and gap[2] == 1 else "no free day"),
    }


def pick_situations(facts):
    """Choose which situations apply. The first one is the headline, the rest are extra notes."""
    if not facts["has_subjects"]:
        return ["no_subjects"]
    if not facts["has_upcoming"]:
        return ["all_passed"]
    if facts["status"] == "nothing_to_do":
        return ["nothing_to_do"]

    if facts["status"] == "triage":
        headline = "triage" if facts["fits_after_triage"] else "cooked"
    elif facts["exam_today"]:
        headline = "exam_today"
    elif facts["status"] == "tight":
        headline = "tight"
    else:
        headline = "on_track"

    situations = [headline]
    if facts["missed_total"] > 0:
        situations.append("missed")
    if facts["has_gap"]:
        situations.append("short_gap")
    return situations


def template_message(facts, tone):
    """Build the message for the given tone from templates (no AI involved)."""
    if tone not in TEMPLATES:
        tone = DEFAULT_TONE
    if facts["status"] == "triage" and not facts["plan_text"]:
        if facts["fits_after_triage"]:
            return f"Reduced coverage: {facts['cuts']}. No study block is scheduled today."
        return (f"Before {facts['tight_name']}, about {facts['need_h']} hours are needed "
                f"and {facts['avail_h']} are available (score {facts['score']}). "
                "No study block fits before the deadline.")
    lines = [TEMPLATES[tone][situation].format(**facts) for situation in pick_situations(facts)]
    return " ".join(lines)


# ---------------------------------------------------------------
# Step 22: optional AI rewriting, with safety checks and a fallback
# ---------------------------------------------------------------

NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?")


def numbers_in(text):
    """All numbers in a text, as rounded values (so '42.0' and '42' count as the same)."""
    return {round(float(match), 2) for match in NUMBER_PATTERN.findall(text)}


def keeps_facts(original, rewritten, names):
    """True only if the rewrite has exactly the same numbers and still names every subject."""
    if numbers_in(original) != numbers_in(rewritten):
        return False
    rewritten_lower = rewritten.lower()
    for name in names:
        if name.lower() in original.lower() and name.lower() not in rewritten_lower:
            return False
        # Preserve explicit task assignments like "Signals 2h" in AI output.
        task = re.compile(re.escape(name) + r"\s+(\d+(?:\.\d+)?)\s*h(?:ours?)?\b", re.I)
        if sorted(map(float, task.findall(original))) != sorted(map(float, task.findall(rewritten))):
            return False
    return True


def get_message(facts, tone, use_ai=False, rewriter=None):
    """Return the message for the chosen tone.

    Returns a dictionary with:
      text   - the message to show
      source - "template" or "ai"
      note   - a short explanation when the AI could not be used
    The plan and every number come from the code. The AI may only reword the text,
    and its answer is thrown away if it changes a number or drops a subject name.
    """
    base = template_message(facts, tone)
    if not use_ai or tone == DEFAULT_TONE or tone not in TONES:
        return {"text": base, "source": "template", "note": ""}

    if rewriter is None:
        try:
            import ai
        except ImportError:
            return {"text": base, "source": "template",
                    "note": "The AI package is not installed, so the built-in wording was used."}
        if not ai.ai_available():
            return {"text": base, "source": "template",
                    "note": "No API key found, so the built-in wording was used."}
        rewriter = ai.rewrite_message

    plain = template_message(facts, DEFAULT_TONE)
    try:
        reply = rewriter(plain, tone, TONES[tone])
    except Exception as error:
        first_line = str(error).splitlines()[0][:150] if str(error) else "unknown error"
        return {"text": base, "source": "template",
                "note": f"AI unavailable ({first_line}), so the built-in wording was used."}

    if not keeps_facts(plain, reply, facts["names"]):
        return {"text": base, "source": "template",
                "note": "The AI changed a number or a subject name, so the built-in wording was used."}
    return {"text": reply, "source": "ai", "note": ""}
