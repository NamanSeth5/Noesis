import textwrap
from datetime import datetime

from storage import DATABASE, Store, StorageError
from ai import ai_available, test_connection
from messages import TONES, gather_facts, get_message, preview_message
from planner import (
    DEFAULT_SETTINGS,
    IST,
    awake_hours_per_day,
    build_schedule,
    done_hours,
    edge_case_notes,
    format_countdown,
    format_plan,
    get_now,
    hours_left,
    needed_hours,
    record_session,
    remaining_hours,
)

STATUS_MESSAGES = {
    "on_track": "On track: the estimated work fits in the time you have.",
    "tight": "Tight: the available hours fall short of the estimated work.",
    "triage": "Not enough time for everything: triage mode is on.",
    "nothing_to_do": "Nothing left to study. Revise lightly and rest.",
}


# ---------------------------------------------------------------
# Input helpers: each one keeps asking until the answer is valid
# ---------------------------------------------------------------

def ask_text(prompt):
    """Keep asking until the user types something that is not empty."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This cannot be empty. Please try again.")


def ask_int(prompt, minimum, maximum):
    """Keep asking until the user types a whole number between minimum and maximum."""
    while True:
        try:
            value = int(input(prompt))
        except ValueError:
            print("Please enter a whole number, for example 4.")
            continue
        if minimum <= value <= maximum:
            return value
        print(f"Please enter a number between {minimum} and {maximum}.")


def ask_float(prompt, minimum, maximum):
    """Keep asking until the user types a number (decimals allowed) in range."""
    while True:
        try:
            value = float(input(prompt))
        except ValueError:
            print("Please enter a number, for example 3 or 3.5.")
            continue
        if minimum <= value <= maximum:
            return value
        print(f"Please enter a number between {minimum:g} and {maximum:g}.")


def ask_yes_no(prompt):
    """Keep asking until the user types y/yes or n/no. Returns True or False."""
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please type y or n.")


def ask_date(prompt):
    """Keep asking until the user types a real date in DD-MM-YYYY format."""
    while True:
        text = input(prompt).strip()
        try:
            return datetime.strptime(text, "%d-%m-%Y").date()
        except ValueError:
            print("Invalid date. Use DD-MM-YYYY with a real date, for example 15-01-2027.")


def ask_time(prompt):
    """Keep asking until the user types a real time in HH:MM (24-hour) format."""
    while True:
        text = input(prompt).strip()
        try:
            return datetime.strptime(text, "%H:%M").time()
        except ValueError:
            print("Invalid time. Use HH:MM in 24-hour format, for example 09:30 or 14:00.")


def ask_exam_datetime():
    """Ask for the exam date and time, and make sure the exam is in the future."""
    while True:
        exam_date = ask_date("Exam date (DD-MM-YYYY): ")
        exam_time = ask_time("Exam start time (HH:MM, 24-hour): ")
        exam_datetime = datetime.combine(exam_date, exam_time, tzinfo=IST)

        if hours_left(exam_datetime) > 0:
            return exam_datetime
        print("That exam time is already in the past. Please enter a future date and time.")


def ask_for_subject():
    """Ask the user for one subject's details and return them as a dictionary."""
    name = ask_text("Subject name: ")
    exam_datetime = ask_exam_datetime()
    difficulty = ask_int("Difficulty (1-5): ", 1, 5)
    units = ask_int("Number of units in the syllabus (1-50): ", 1, 50)

    return {
        "name": name,
        "exam_datetime": exam_datetime,
        "difficulty": difficulty,
        "units": units,
        "hours_done": 0.0,
        "hours_missed": 0.0,
    }


# ---------------------------------------------------------------
# Showing subjects
# ---------------------------------------------------------------

def format_dt(value):
    """Format a datetime like '15 Jan 2027, 09:30 AM'."""
    return value.strftime("%d %b %Y, %I:%M %p")


def show_subject(number, subject, now):
    """Print one subject in a readable block."""
    print(f"{number}. {subject['name'].upper()}")
    print(f"   Exam: {format_dt(subject['exam_datetime'])}")
    print(f"   Countdown: {format_countdown(subject['exam_datetime'], now)}")
    print(f"   Difficulty: {subject['difficulty']}/5   Units: {subject['units']}")
    print(
        f"   Estimated work: {needed_hours(subject):.1f}h   "
        f"done: {done_hours(subject):.1f}h   "
        f"missed: {subject.get('hours_missed', 0.0):.1f}h   "
        f"left: {remaining_hours(subject):.1f}h"
    )


def view_subjects(subjects):
    """Print every subject, numbered from 1."""
    if not subjects:
        print("No subjects yet. Choose option 1 to add one.")
        return
    now = get_now()
    print()
    print(f"Now (India): {format_dt(now)}")
    for number, subject in enumerate(subjects, start=1):
        show_subject(number, subject, now)


def choose_subject(subjects, action):
    """Show the subjects and ask which one. Returns its list index, or None if there are none."""
    if not subjects:
        print("No subjects yet. Add one first.")
        return None
    view_subjects(subjects)
    number = ask_int(f"Number of the subject to {action}: ", 1, len(subjects))
    return number - 1


# ---------------------------------------------------------------
# Edit and delete
# ---------------------------------------------------------------

def edit_subject(subjects, store):
    """Let the user change one field of one subject."""
    index = choose_subject(subjects, "edit")
    if index is None:
        return

    subject = subjects[index]
    print("What do you want to change?")
    print("1. Name")
    print("2. Exam date and time")
    print("3. Difficulty")
    print("4. Units")
    print("5. Cancel")
    choice = ask_int("Your choice: ", 1, 5)

    if choice == 1:
        subject["name"] = ask_text("New subject name: ")
    elif choice == 2:
        subject["exam_datetime"] = ask_exam_datetime()
    elif choice == 3:
        subject["difficulty"] = ask_int("New difficulty (1-5): ", 1, 5)
    elif choice == 4:
        subject["units"] = ask_int("New number of units (1-50): ", 1, 50)
    else:
        print("Nothing changed.")
        return
    store.update_subject(subject)
    print("Subject updated.")


def delete_subject(subjects, store):
    """Delete one subject after asking for confirmation."""
    index = choose_subject(subjects, "delete")
    if index is None:
        return

    name = subjects[index]["name"]
    if ask_yes_no(f"Delete {name}? (y/n): "):
        store.delete_subject(subjects[index]["id"])
        print(f"Deleted {name}.")
    else:
        print("Nothing deleted.")


# ---------------------------------------------------------------
# Settings
# ---------------------------------------------------------------

def limit_daily_hours(settings):
    """Make sure study hours per day never exceed the hours you are awake and free."""
    awake = awake_hours_per_day(settings)
    if settings["hours_per_day"] > awake:
        settings["hours_per_day"] = awake
        print(f"Study hours per day lowered to {awake:g}, the most that fits after sleep and breaks.")


def choose_tone(settings):
    """Let the user pick the tone of Noesis messages and show a preview."""
    keys = list(TONES)
    print()
    print("Choose a tone for Noesis messages:")
    for number, key in enumerate(keys, start=1):
        print(f"{number}. {TONES[key]}")
    choice = ask_int(f"Your choice (1-{len(keys)}): ", 1, len(keys))
    settings["tone"] = keys[choice - 1]
    print()
    print("Preview (made-up numbers):")
    print(textwrap.fill(preview_message(settings["tone"]), width=80))


def toggle_ai(settings):
    """Turn AI rewriting on or off. It needs an API key in the .env file."""
    if settings["use_ai"]:
        settings["use_ai"] = False
        print("AI rewriting is now off.")
    elif not ai_available():
        print("No API key found, so AI rewriting stays off.")
        print("Create a file named .env in the Noesis folder containing this line:")
        print("GEMINI_API_KEY=your-key-here")
        print("Get a key at aistudio.google.com, save the file, and restart the program.")
    else:
        settings["use_ai"] = True
        print("AI rewriting is now on. Numbers and the plan still come from the code.")


def run_ai_test():
    """Send one small request to the AI and report what happened."""
    print("Testing the AI connection...")
    worked, message = test_connection()
    print(("OK: " if worked else "Problem: ") + message)


def change_settings(settings, store):
    """Let the user change study hours, sleep, breaks, buffer, tone and AI rewriting."""
    while True:
        if settings["use_ai"]:
            ai_text = "on"
        elif ai_available():
            ai_text = "off"
        else:
            ai_text = "off (no API key found)"

        print()
        print("Settings")
        print(f"1. Study hours per day: {settings['hours_per_day']:g}")
        print(f"2. Sleep hours per day: {settings['sleep_hours']:g}")
        print(f"3. Meals and breaks per day (hours): {settings['break_hours']:g}")
        print(f"4. Buffer before each exam (hours): {settings['buffer_hours']:g}")
        print(f"5. Message tone: {settings['tone']}")
        print(f"6. AI rewriting of messages: {ai_text}")
        print("7. Test the AI connection")
        print("8. Back to the main menu")
        choice = ask_int("Choose (1-8): ", 1, 8)

        if choice == 1:
            most = awake_hours_per_day(settings)
            settings["hours_per_day"] = ask_float(
                f"Study hours per day (0.5-{most:g}): ", 0.5, most
            )
        elif choice == 2:
            settings["sleep_hours"] = ask_float("Sleep hours per day (0-12): ", 0, 12)
            limit_daily_hours(settings)
        elif choice == 3:
            settings["break_hours"] = ask_float("Meals and breaks per day (0-8): ", 0, 8)
            limit_daily_hours(settings)
        elif choice == 4:
            settings["buffer_hours"] = ask_float("Buffer before each exam in hours (0-24): ", 0, 24)
        elif choice == 5:
            choose_tone(settings)
        elif choice == 6:
            toggle_ai(settings)
        elif choice == 7:
            run_ai_test()
        else:
            return
        if choice <= 6:
            store.save_settings(settings)
        if choice in (1, 2, 3, 4):
            print("Settings updated.")


# ---------------------------------------------------------------
# Plan, feasibility and triage
# ---------------------------------------------------------------

def print_feasibility(schedule):
    """Print hours needed versus hours available for every upcoming exam."""
    print()
    print("Feasibility (work still needed vs. study hours available before each exam)")
    for row in schedule["rows"]:
        score_text = "n/a" if row["score"] is None else f"{row['score']:.2f}"
        print(
            f"  {row['name'].upper()}: needs {row['need']:.1f}h "
            f"(all exams up to this one: {row['cumulative_need']:.1f}h), "
            f"available {row['available']:.1f}h, score {score_text}"
        )
    overall = "n/a" if schedule["score"] is None else f"{schedule['score']:.2f}"
    print(f"Overall score: {overall}. {STATUS_MESSAGES[schedule['status']]}")


def print_triage(result):
    """Print how many units to cover in each subject when time is short."""
    print()
    print("TRIAGE MODE: cover only the most important units of each subject.")
    for item in result["items"]:
        print(
            f"  {item['name'].upper()}: cover {item['kept_units']} of {item['units']} units "
            f"(about {item['need']:.1f}h of work)"
        )
    if result["score"] is None:
        print("Your completed hours already cover all retained units.")
    elif result["fits"]:
        print(f"With these cuts the plan fits (score {result['score']:.2f}).")
    else:
        print("Even this minimum is very tight. Protect your sleep and go for the highest-yield topics.")
    print("Which units to keep will come from past-paper frequency once topic analysis is added.")


def print_plan(schedule, hours_per_day):
    """Print today's study plan."""
    plan = schedule["plan"]
    print()
    if not plan:
        print("Nothing to study today.")
        return
    print("Today's plan:")
    for entry in plan:
        print(f"  {entry['name'].upper()}: {entry['hours']:g}h ({entry['days_left']} day(s) to the exam)")
    total = sum(entry["hours"] for entry in plan)
    print(f"Total: {total:g}h of your {hours_per_day:g}h")
    print(format_plan(plan))


def print_message(subjects, settings, schedule):
    """Print Noesis's message in the chosen tone."""
    facts = gather_facts(subjects, schedule)
    result = get_message(facts, settings["tone"], settings["use_ai"])
    print()
    print("Noesis says:")
    print(textwrap.fill(result["text"], width=80))
    if result["note"]:
        print(f"({result['note']})")


def show_plan(subjects, settings):
    """Show the message, countdowns, warnings, feasibility, triage (if needed) and today's plan."""
    schedule = build_schedule(subjects, settings)
    now = schedule["now"]

    print()
    print(f"Now (India): {format_dt(now)}")
    print_message(subjects, settings, schedule)
    if not subjects:
        return

    print()
    print("Countdown:")
    for subject in subjects:
        print(f"  {subject['name'].upper()}: {format_countdown(subject['exam_datetime'], now)}")

    for note in edge_case_notes(subjects, now):
        print(f"Note: {note}")

    if not schedule["rows"]:
        print("No upcoming exams left. Add a subject or change an exam date.")
        return

    print_feasibility(schedule)
    if schedule["triage"] is not None:
        print_triage(schedule["triage"])
    print_plan(schedule, settings["hours_per_day"])


def log_sessions(subjects, settings, last_logged, store):
    """Ask whether each of today's tasks was done or missed, and record it."""
    schedule = build_schedule(subjects, settings)
    plan = schedule["plan"]
    if not plan:
        print("There is nothing planned for today, so there is nothing to log.")
        return

    today = schedule["now"].date()
    if last_logged == today:
        if not ask_yes_no("You already logged today. Log again? (y/n): "):
            return

    print("Mark each task: y = done, n = missed.")
    done_count = 0
    for entry in plan:
        done = ask_yes_no(f"{entry['name']} {entry['hours']:g}h - did you finish it? (y/n): ")
        record_session(entry["subject"], entry["hours"], done)
        if done:
            done_count += 1

    store.save_progress([entry["subject"] for entry in plan], today)
    print(f"Logged: {done_count} done, {len(plan) - done_count} missed.")
    print("Missed hours stay on your list and are spread over the days that remain.")
    print("Work still left:")
    for subject in subjects:
        print(f"  {subject['name'].upper()}: {remaining_hours(subject):.1f}h")


# ---------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------

def print_menu():
    print()
    print("===== NOESIS =====")
    print(f"Now (India): {format_dt(get_now())}")
    print("1. Add a subject")
    print("2. View subjects")
    print("3. Edit a subject")
    print("4. Delete a subject")
    print("5. Show today's plan")
    print("6. Log today's sessions (done or missed)")
    print("7. Settings")
    print("8. Quit")


def run_planner(store):
    print("Welcome to Noesis, your exam planner.")
    while True:
        subjects, settings, last_logged = store.load()
        if settings is None:
            settings = dict(DEFAULT_SETTINGS)
            most = awake_hours_per_day(settings)
            settings["hours_per_day"] = ask_float(
                f"Hours you can study per day (0.5-{most:g}): ", 0.5, most
            )
            store.save_settings(settings)
            print("Study hours saved. Adjust sleep, meals, breaks and the exam buffer in Settings.")
        print_menu()
        choice = ask_int("Choose an option (1-8): ", 1, 8)

        try:
            if choice == 1:
                store.add_subject(ask_for_subject())
                print("Subject added.")
            elif choice == 2:
                view_subjects(subjects)
            elif choice == 3:
                edit_subject(subjects, store)
            elif choice == 4:
                delete_subject(subjects, store)
            elif choice == 5:
                show_plan(subjects, settings)
            elif choice == 6:
                log_sessions(subjects, settings, last_logged, store)
            elif choice == 7:
                change_settings(settings, store)
            else:
                print("Good luck with your exams!")
                break
        except StorageError as error:
            print(f"Change could not be saved. {error}")


def main(database_path=DATABASE):
    try:
        run_planner(Store(database_path))
    except StorageError as error:
        print(f"Cannot open the planner. {error}")


if __name__ == "__main__":
    main()
