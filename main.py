from datetime import datetime

from planner import IST


def ask_for_subject():
    """Ask the user for one subject's details and return them as a dictionary."""
    name = input("Subject name: ")
    exam_date = input("Exam date (DD-MM-YYYY): ")
    exam_time = input("Exam start time (HH:MM, 24-hour): ")
    difficulty = int(input("Difficulty (1-5): "))
    units = int(input("Number of units in the syllabus: "))
    hours_per_day = float(input("Hours you can study per day: "))

    exam_datetime = datetime.strptime(f"{exam_date} {exam_time}", "%d-%m-%Y %H:%M")
    exam_datetime = exam_datetime.replace(tzinfo=IST)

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