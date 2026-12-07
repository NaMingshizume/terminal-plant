from __future__ import annotations

from datetime import datetime

from .utils import parse_time, timestamp


def record(plant: dict, at: datetime, kind: str, message: str, **details) -> dict:
    event = {"index": len(plant["events"]), "at": timestamp(at),
             "kind": kind, "message": message, **details}
    plant["events"].append(event)
    if kind in ("shoot", "extension", "branch", "leaf"):
        plant["environment_memory"]["recent_growth"].append(event["at"])
        del plant["environment_memory"]["recent_growth"][:-32]
    return event


def log_lines(plant: dict, limit: int | None = 12) -> list[str]:
    events = plant["events"] if limit is None else plant["events"][-limit:]
    return [f"  {parse_time(event['at']).strftime('%Y-%m-%d %H:%M')}  {event['message']}" for event in events]


def recent_message(events: list[dict]) -> str:
    meaningful = [event for event in events if event["kind"] != "season"]
    return meaningful[-1]["message"] if meaningful else "它只是安静地过了一会儿。"
