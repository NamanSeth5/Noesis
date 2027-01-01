from datetime import datetime

from planner import hours_left, IST
from storage import save_subjects, load_subjects


def main():
    subjects = load_subjects()
    print("Saved subjects:", len(subjects))

    exam = datetime(2027, 1, 15, 9, 30, tzinfo=IST)
    print("Hours left:", round(hours_left(exam), 1))


if __name__ == "__main__":
    main()