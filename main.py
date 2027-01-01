from datetime import datetime

from planner import IST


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
        print(f"Please enter a number between {minimum} and {maximum}.")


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

        if exam_datetime > datetime.now(IST):
            return exam_datetime
        print("That exam time is already in the past. Please enter a future date and time.")


def ask_for_subject():
    """Ask the user for one subject's details and return them as a dictionary."""
    name = ask_text("Subject name: ")
    exam_datetime = ask_exam_datetime()
    difficulty = ask_int("Difficulty (1-5): ", 1, 5)
    units = ask_int("Number of units in the syllabus (1-50): ", 1, 50)
    hours_per_day = ask_float("Hours you can study per day (0.5-16): ", 0.5, 16)

    return {
        "name": name,
        "exam_datetime": exam_datetime,
        "difficulty": difficulty,
        "units": units,
        "hours_per_day": hours_per_day,
    }


def main():
    subjects = []

    subject = ask_for_subject()
    subjects.append(subject)

    print()
    print("Your subjects:")
    for s in subjects:
        print(f"Subject: {s['name'].upper()}")
        print(f"Exam: {s['exam_datetime'].strftime('%d %b %Y, %I:%M %p')}")
        print(f"Difficulty: {s['difficulty']}")
        print(f"Units in syllabus: {s['units']}")
        print(f"Study hours per day: {s['hours_per_day']}")


if __name__ == "__main__":
    main()