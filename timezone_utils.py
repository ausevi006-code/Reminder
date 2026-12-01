"""Timezone parsing helpers, including the legacy MSK shortcut."""
from dateutil.tz import gettz

ALIASES = {
    'MSK': 'Europe/Moscow',
    'UTC+3': 'Europe/Moscow',
    'UTC+03': 'Europe/Moscow',
    'UTC': 'UTC',
}


def resolve_timezone(name: str):
    if not name or not name.strip():
        return None
    normalized = ALIASES.get(name.strip().upper(), name.strip())
    return gettz(normalized)
