from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def hours_left(exam_time):
    """Return the hours remaining until exam_time."""
    now = datetime.now(IST)
    return (exam_time - now).total_seconds() / 3600