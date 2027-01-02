from datetime import datetime

import ai
from messages import (
    PREVIEW_FACTS,
    SITUATIONS,
    TEMPLATES,
    TONES,
    gather_facts,
    get_message,
    keeps_facts,
    numbers_in,
    pick_situations,
    preview_message,
    template_message,
)
from planner import IST, DEFAULT_SETTINGS, build_schedule

# A fixed "now": 10 Jan 2027, 12:00 India time.
NOW = datetime(2027, 1, 10, 12, 0, tzinfo=IST)

SETTINGS = {
    "hours_per_day": 6.0,
    "sleep_hours": 7.0,
    "break_hours": 3.0,
    "buffer_hours": 2.0,
}


def exam(day, hour=9, minute=30):
    return datetime(2027, 1, day, hour, minute, tzinfo=IST)


def subject(name, difficulty, units, exam_time, missed=0.0):
    return {
        "name": name,
        "difficulty": difficulty,
        "units": units,
        "exam_datetime": exam_time,
        "hours_done": 0.0,
        "hours_missed": missed,
    }


def facts_for(subjects):
    schedule = build_schedule(subjects, SETTINGS, NOW)
    return gather_facts(subjects, schedule)


# Scenarios that produce each situation
def on_track():
    return [subject("Signals", 2, 3, exam(20))]


def tight():
    return [subject("Signals", 2, 7, exam(12, 12, 0))]          # needs 14h, 12h available


def triage_that_fits():
    return [
        subject("A", 3, 4, exam(13, 12, 0)),
        subject("B", 3, 10, exam(13, 12, 0)),
    ]


def cooked():
    return [subject("Microprocessors", 5, 10, exam(11, 9, 30))]


def exam_today():
    return [subject("Signals", 1, 1, exam(10, 18, 0))]


# ---------- the tone list and the templates (Steps 19 and 20) ----------

def test_default_settings_store_a_valid_tone():
    assert DEFAULT_SETTINGS["tone"] in TONES
    assert DEFAULT_SETTINGS["use_ai"] is False


def test_there_are_five_tones():
    assert set(TONES) == {"professional", "casual", "coach", "hype", "roast"}


def test_every_tone_has_a_template_for_every_situation():
    for tone in TONES:
        assert set(TEMPLATES[tone]) == set(SITUATIONS), tone


def test_every_template_fills_in_without_errors():
    facts = facts_for(triage_that_fits())
    for tone in TONES:
        for situation in SITUATIONS:
            TEMPLATES[tone][situation].format(**facts)     # must not raise KeyError


def test_preview_works_for_every_tone():
    for tone in TONES:
        assert preview_message(tone)
    for tone in TONES:
        for situation in SITUATIONS:
            TEMPLATES[tone][situation].format(**PREVIEW_FACTS)


def test_facts_always_have_the_same_keys():
    empty = facts_for([])
    full = facts_for(cooked())
    assert set(empty) == set(full)


# ---------- choosing the situation (Step 21) ----------

def test_no_subjects():
    assert pick_situations(facts_for([])) == ["no_subjects"]


def test_only_past_exams():
    assert pick_situations(facts_for([subject("Old", 3, 4, exam(9))])) == ["all_passed"]


def test_on_track():
    assert pick_situations(facts_for(on_track())) == ["on_track"]


def test_tight():
    assert pick_situations(facts_for(tight())) == ["tight"]


def test_triage_that_fits_after_cutting():
    assert pick_situations(facts_for(triage_that_fits())) == ["triage"]


def test_cooked_when_even_the_minimum_does_not_fit():
    assert pick_situations(facts_for(cooked())) == ["cooked"]


def test_exam_today():
    assert pick_situations(facts_for(exam_today())) == ["exam_today"]


def test_missed_hours_add_a_second_line():
    subjects = [subject("Signals", 2, 3, exam(20), missed=2.0)]
    assert pick_situations(facts_for(subjects)) == ["on_track", "missed"]


def test_one_free_day_between_exams():
    subjects = [subject("Signals", 2, 3, exam(12)), subject("VLSI", 2, 3, exam(14))]
    facts = facts_for(subjects)
    assert facts["has_gap"] is True
    assert facts["gap_text"] == "one free day"
    assert "short_gap" in pick_situations(facts)


def test_back_to_back_exams_have_no_free_day():
    subjects = [subject("Signals", 2, 3, exam(12)), subject("VLSI", 2, 3, exam(13))]
    facts = facts_for(subjects)
    assert facts["has_gap"] is True
    assert facts["gap_text"] == "no free day"


def test_two_exams_on_the_same_day_are_not_reported_as_a_gap():
    subjects = [subject("Signals", 2, 3, exam(15, 9, 30)), subject("VLSI", 2, 3, exam(15, 14, 0))]
    assert facts_for(subjects)["has_gap"] is False


def test_exams_with_plenty_of_space_give_no_gap_warning():
    subjects = [subject("Signals", 2, 3, exam(14)), subject("VLSI", 2, 3, exam(20))]
    assert facts_for(subjects)["has_gap"] is False


def test_gap_far_in_the_future_is_ignored():
    subjects = [subject("Signals", 2, 3, datetime(2027, 3, 1, 9, 30, tzinfo=IST)),
                subject("VLSI", 2, 3, datetime(2027, 3, 3, 9, 30, tzinfo=IST))]
    assert facts_for(subjects)["has_gap"] is False


# ---------- honest messages in every tone ----------

def test_cooked_message_in_every_tone_states_the_real_numbers():
    facts = facts_for(cooked())
    for tone in TONES:
        text = template_message(facts, tone)
        assert facts["need_h"] in text, tone
        assert facts["avail_h"] in text, tone
        assert facts["score"] in text, tone
        assert "Microprocessors" in text, tone


def test_casual_cooked_message_keeps_the_cooked_bro_style():
    text = template_message(facts_for(cooked()), "casual")
    assert "cooked, bro" in text
    assert "No worries" in text


def test_on_track_message_never_says_cooked():
    facts = facts_for(on_track())
    for tone in TONES:
        assert "cooked" not in template_message(facts, tone).lower(), tone


def test_unknown_tone_falls_back_to_professional():
    facts = facts_for(on_track())
    assert template_message(facts, "nonsense") == template_message(facts, "professional")


def test_message_includes_the_plan_and_score():
    facts = facts_for(on_track())
    text = template_message(facts, "professional")
    assert facts["plan_text"] in text
    assert facts["score"] in text


# ---------- AI safety net (Step 22) ----------

def test_numbers_in_treats_42_and_42_point_0_as_equal():
    assert numbers_in("needs 42.0 hours") == numbers_in("needs 42 hours")


def test_keeps_facts_accepts_a_faithful_rewrite():
    original = "Before Signals you need about 22.0 hours and have about 14.0 (score 0.64)."
    rewritten = "Bro, Signals needs 22.0 hours and you only have 14.0 (score 0.64)."
    assert keeps_facts(original, rewritten, ["Signals"])


def test_keeps_facts_rejects_a_changed_number():
    original = "Signals needs about 22.0 hours (score 0.64)."
    assert not keeps_facts(original, "Signals needs about 12.0 hours (score 0.64).", ["Signals"])


def test_swapping_task_hours_falls_back_to_local_template():
    subjects = [subject("Signals", 2, 5, exam(20)), subject("VLSI", 2, 10, exam(20))]
    facts = facts_for(subjects)
    assert facts["plan_text"] == "VLSI 4h, Signals 2h"
    result = get_message(facts, "coach", use_ai=True, rewriter=lambda text, *_:
                         text.replace("VLSI 4h, Signals 2h", "VLSI 2h, Signals 4h"))
    assert result["source"] == "template"
    assert facts["plan_text"] in result["text"]


def test_tight_messages_acknowledge_the_shortfall():
    facts = facts_for(tight())
    for tone in TONES:
        text = template_message(facts, tone)
        assert facts["score"] in text and "fits" not in text.lower()


def test_keeps_facts_rejects_an_invented_number():
    original = "Signals needs about 22.0 hours."
    assert not keeps_facts(original, "Signals needs about 22.0 hours, so do 3 sessions.", ["Signals"])


def test_keeps_facts_rejects_a_missing_number():
    original = "Signals needs about 22.0 hours (score 0.64)."
    assert not keeps_facts(original, "Signals needs about 22.0 hours.", ["Signals"])


def test_keeps_facts_rejects_a_dropped_subject_name():
    original = "Signals needs about 22.0 hours."
    assert not keeps_facts(original, "That subject needs about 22.0 hours.", ["Signals"])


def test_ai_is_not_called_when_switched_off():
    calls = []

    def fake(text, tone, description):
        calls.append(text)
        return text

    result = get_message(facts_for(cooked()), "casual", use_ai=False, rewriter=fake)
    assert result["source"] == "template"
    assert calls == []


def test_ai_is_not_called_for_the_professional_tone():
    calls = []

    def fake(text, tone, description):
        calls.append(text)
        return text

    result = get_message(facts_for(cooked()), "professional", use_ai=True, rewriter=fake)
    assert result["source"] == "template"
    assert calls == []


def test_a_good_ai_rewrite_is_used():
    facts = facts_for(cooked())

    def fake(text, tone, description):
        return "Bro. " + text

    result = get_message(facts, "casual", use_ai=True, rewriter=fake)
    assert result["source"] == "ai"
    assert result["text"].startswith("Bro. ")


def test_ai_receives_the_plain_message_not_the_toned_one():
    facts = facts_for(cooked())
    seen = []

    def fake(text, tone, description):
        seen.append((text, tone))
        return text

    get_message(facts, "roast", use_ai=True, rewriter=fake)
    assert seen[0][0] == template_message(facts, "professional")
    assert seen[0][1] == "roast"


def test_an_ai_rewrite_that_changes_a_number_is_rejected():
    facts = facts_for(cooked())

    def fake(text, tone, description):
        return text.replace(facts["avail_h"], "99.9")

    result = get_message(facts, "casual", use_ai=True, rewriter=fake)
    assert result["source"] == "template"
    assert "changed a number" in result["note"]
    assert facts["avail_h"] in result["text"]


def test_an_ai_error_falls_back_to_the_template():
    facts = facts_for(cooked())

    def broken(text, tone, description):
        raise RuntimeError("503 service unavailable\nmore details")

    result = get_message(facts, "hype", use_ai=True, rewriter=broken)
    assert result["source"] == "template"
    assert result["text"] == template_message(facts, "hype")
    assert "503 service unavailable" in result["note"]
    assert "more details" not in result["note"]


def test_missing_api_key_falls_back_to_the_template(monkeypatch):
    monkeypatch.setattr(ai, "get_api_key", lambda: "")
    facts = facts_for(cooked())
    result = get_message(facts, "casual", use_ai=True)
    assert result["source"] == "template"
    assert "No API key" in result["note"]


def test_the_api_key_never_appears_in_error_text(monkeypatch):
    monkeypatch.setattr(ai, "get_api_key", lambda: "SECRET123")

    class BoomModels:
        def generate_content(self, **kwargs):
            raise RuntimeError("request to https://x?key=SECRET123 failed")

    class BoomClient:
        def __init__(self, *args, **kwargs):
            self.models = BoomModels()

    import google.genai as genai
    monkeypatch.setattr(genai, "Client", BoomClient)

    try:
        ai.rewrite_message("Today: Signals 2h.", "casual", "friendly")
    except ai.AIError as error:
        assert "SECRET123" not in str(error)
        assert "***" in str(error)
    else:
        raise AssertionError("AIError was not raised")


def test_instruction_tells_the_ai_to_keep_numbers_and_names():
    text = ai.build_instruction("casual", "friendly")
    assert "exactly as written" in text
    assert "Do not add new facts" in text
