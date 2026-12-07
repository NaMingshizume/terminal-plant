from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone


def timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("Time must include a timezone")
    return value.isoformat(timespec="microseconds")


def parse_time(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("Saved time must include a timezone")
    return result


def now() -> datetime:
    offset = os.environ.get("TERMINAL_PLANT_UTC_OFFSET")
    if offset:
        sign = -1 if offset.startswith("-") else 1
        hours, minutes = offset.lstrip("+-").split(":")
        return datetime.now(timezone(sign * timedelta(hours=int(hours), minutes=int(minutes))))
    return datetime.now().astimezone()
