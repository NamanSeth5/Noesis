from datetime import datetime

from planner import IST, daily_plan, days_left, format_plan, hours_left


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
        print(f"Please enter a number between {minimum} and {maximum}.")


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
    }


# ---------------------------------------------------------------
# Showing subjects
# ---------------------------------------------------------------

def describe_time_left(exam_datetime):
    """Return a short text such as '5 day(s) left (122.5 hours)'."""
    hours = hours_left(exam_datetime)
    if hours <= 0:
        return "exam time has passed"
    return f"{days_left(exam_datetime)} day(s) left ({hours:.1f} hours)"


def show_subject(number, subject):
    """Print one subject in a readable block."""
    exam_text = subject["exam_datetime"].strftime("%d %b %Y, %I:%M %p")
    print(f"{number}. {subject['name'].upper()}")
    print(f"   Exam: {exam_text}")
    print(f"   Difficulty: {subject['difficulty']}/5   Units: {subject['units']}")
    print(f"   Time left: {describe_time_left(subject['exam_datetime'])}")


def view_subjects(subjects):
    """Print every subject, numbered from 1."""
    if not subjects:
        print("No subjects yet. Choose option 1 to add one.")
        return
    print()
    for number, subject in enumerate(subjects, start=1):
        show_subject(number, subject)


def choose_subject(subjects, action):
    """Show the subjects and ask which one. Returns its list index, or None if there are none."""
    if not subjects:
        print("No subjects yet. Add one first.")
        return None
    view_subjects(subjects)
    number = ask_int(f"Number of the subject to {action}: ", 1, len(subjects))
    return number - 1


# ---------------------------------------------------------------
# Edit, delete, plan
# ---------------------------------------------------------------

def edit_subject(subjects):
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
    print("Subject updated.")


def delete_subject(subjects):
    """Delete one subject after asking for confirmation."""
    index = choose_subject(subjects, "delete")
    if index is None:
        return

    name = subjects[index]["name"]
    if ask_yes_no(f"Delete {name}? (y/n): "):
        subjects.pop(index)
        print(f"Deleted {name}.")
    else:
        print("Nothing deleted.")


def show_plan(subjects, hours_per_day):
    """Print today's plan and the days left for each subject in it."""
    if not subjects:
        print("Add a subject first.")
        return

    plan = daily_plan(subjects, hours_per_day)
    print()
    print(format_plan(plan))
    print(f"(Based on {hours_per_day:g} study hours per day)")
    for item in plan:
        print(f"  {item['name']}: {item['days_left']} day(s) to the exam")


# ---------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------

def print_menu():
    print()
    print("===== NOESIS =====")
    print("1. Add a subject")
    print("2. View subjects")
    print("3. Edit a subject")
    print("4. Delete a subject")
    print("5. Show today's plan")
    print("6. Change daily study hours")
    print("7. Quit")


def main():
    print("Welcome to Noesis, your exam planner.")
    subjects = []
    hours_per_day = ask_float("Hours you can study per day (0.5-16): ", 0.5, 16)

    while True:
        print_menu()
        choice = ask_int("Choose an option (1-7): ", 1, 7)

        if choice == 1:
            subjects.append(ask_for_subject())
            print("Subject added.")
        elif choice == 2:
            view_subjects(subjects)
        elif choice == 3:
            edit_subject(subjects)
        elif choice == 4:
            delete_subject(subjects)
        elif choice == 5:
            show_plan(subjects, hours_per_day)
        elif choice == 6:
            hours_per_day = ask_float("New hours per day (0.5-16): ", 0.5, 16)
            print("Study hours updated.")
        else:
            print("Good luck with your exams!")
            break


if __name__ == "__main__":
    main()