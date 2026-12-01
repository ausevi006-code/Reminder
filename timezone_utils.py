from datetime import datetime
try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:
    from backports.zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def resolve_timezone(value: str):
    """Resolve IANA timezone names and common MSK aliases."""
    if not value:
        return ZoneInfo('UTC')
    normalized = value.strip()
    aliases = {'MSK': 'Europe/Moscow', 'UTC+3': 'Europe/Moscow', 'UTC+03': 'Europe/Moscow'}
    normalized = aliases.get(normalized.upper(), normalized)
    try:
        return ZoneInfo(normalized)
    except (ZoneInfoNotFoundError, Exception):
        return None


def get_local_now(timezone_name: str) -> datetime:
    tz = resolve_timezone(timezone_name)
    if tz is None:
        tz = ZoneInfo('UTC')
    return datetime.now(tz)
