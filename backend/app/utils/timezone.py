from datetime import datetime
from zoneinfo import ZoneInfo

def get_ist_now() -> datetime:
    """Return the current time in Indian Standard Time (IST) as a naive datetime object."""
    return datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)
