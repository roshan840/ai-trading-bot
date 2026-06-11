from datetime import datetime, timedelta, timezone

# Indian Standard Time (IST) Offset: UTC + 5:30
IST_OFFSET = timezone(timedelta(hours=5, minutes=30))

def get_current_ist() -> datetime:
    """Returns the current date and time in Indian Standard Time (IST)."""
    return datetime.now(timezone.utc).astimezone(IST_OFFSET)

def is_weekend(dt: datetime) -> bool:
    """Checks if a given datetime falls on a weekend."""
    return dt.weekday() >= 5

def parse_iso_timestamp(ts_str: str) -> datetime:
    """Safely parses ISO 8601 strings into datetime objects."""
    try:
        # Standard format
        return datetime.fromisoformat(ts_str)
    except ValueError:
        # Handle custom formats or strip offsets if needed
        return datetime.strptime(ts_str[:19], "%Y-%m-%dT%H:%M:%S")
