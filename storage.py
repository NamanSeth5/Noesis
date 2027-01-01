import json
from pathlib import Path

DATA_FILE = Path("data/subjects.json")


def save_subjects(subjects):
    DATA_FILE.parent.mkdir(exist_ok=True)
    with open(DATA_FILE, "w") as f:
        json.dump(subjects, f, indent=2)


def load_subjects():
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE) as f:
        return json.load(f)