from datetime import datetime, timedelta

IST_OFFSET = timedelta(hours=5, minutes=30)


def ist_today_start_utc() -> datetime:
    """Return the UTC timestamp corresponding to 00:00:00 IST today."""
    now_ist = datetime.utcnow() + IST_OFFSET
    ist_midnight = now_ist.replace(hour=0, minute=0, second=0, microsecond=0)
    return ist_midnight - IST_OFFSET
