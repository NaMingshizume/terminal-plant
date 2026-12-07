from datetime import datetime, timedelta

from .events import record
from .utils import parse_time, timestamp


def water(plant: dict, at: datetime) -> str:
    history = plant["environment_memory"]["water_history"]
    if history and at - parse_time(history[-1]) < timedelta(hours=12):
        return "土壤还微微湿润，让它慢慢吸收就好。"
    history.append(timestamp(at))
    del history[:-64]
    plant["environment_memory"]["water_until"] = timestamp(at + timedelta(days=5))
    message = "土壤的颜色稍微深了一点。"
    record(plant, at, "water", message)
    return message


def water_factor(plant: dict, start: datetime, end: datetime) -> float:
    # Integrate wet time so an offline step does not miss water that expired
    # between two scheduled growth events. Overlapping waterings never stack.
    duration = (end - start).total_seconds()
    if duration <= 0:
        return 1.0
    covered = 0.0
    previous_end = start
    for value in plant["environment_memory"]["water_history"]:
        wet_start = max(start, parse_time(value), previous_end)
        wet_end = min(end, parse_time(value) + timedelta(days=5))
        if wet_end > wet_start:
            covered += (wet_end - wet_start).total_seconds()
            previous_end = wet_end
    return 1.0 + 0.3 * min(1.0, covered / duration)


def set_sleep(plant: dict, at: datetime, sleeping: bool) -> str:
    if plant["sleeping"] == sleeping:
        return "它已经在安静地休眠。" if sleeping else "它已经醒着了。"
    plant["sleeping"] = sleeping
    memory = plant["environment_memory"]["dormancy_history"]
    memory.append({"at": timestamp(at), "sleeping": sleeping})
    del memory[:-64]
    text = "它开始安静地休眠，时间仍会被记住。" if sleeping else "它醒过来了，继续按自己的节奏生长。"
    record(plant, at, "sleep" if sleeping else "wake", text)
    return text
