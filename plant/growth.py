from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import math

from .care import water_factor
from .events import record
from .genetics import random_value
from .season import SEASON_NAMES, growth_factor, season_at
from .structure import active_nodes, add_node, tips
from .utils import parse_time, timestamp

DAY = 86400
MAX_STEPS = 4096


@dataclass
class AdvanceResult:
    ticks: int
    events: list[dict]
    clock_warning: bool = False


def interval_seconds(age_seconds: float) -> int:
    # Absolute age determines resolution; opening frequency never chooses it.
    if age_seconds < 30 * DAY:
        return 6 * 3600
    if age_seconds < 365 * DAY:
        return DAY
    if age_seconds < 10 * 365 * DAY:
        return 7 * DAY
    if age_seconds < 50 * 365 * DAY:
        return 30 * DAY
    if age_seconds < 100 * 365 * DAY:
        return 90 * DAY
    if age_seconds < 500 * 365 * DAY:
        return 365 * DAY
    return 10 * 365 * DAY


def simulate_step(plant: dict, at: datetime, elapsed_days: float) -> None:
    local_at = at.astimezone(parse_time(plant["birth_time"]).tzinfo)
    season = season_at(local_at)
    memory = plant["environment_memory"]["season_history"]
    if not memory or memory[-1]["season"] != season:
        memory.append({"at": timestamp(at), "season": season})
        del memory[:-32]
        if len(memory) > 1:
            record(plant, at, "season", f"花盆里也到了{SEASON_NAMES[season]}天。")
    if plant["sleeping"]:
        return
    genes = plant["genetics"]
    age_days = (at - parse_time(plant["birth_time"])).total_seconds() / DAY
    value = lambda label: random_value(plant["seed"], plant["tick_index"], label)
    environment = growth_factor(season, genes["seasonality"]) * water_factor(
        plant, at - timedelta(days=elapsed_days), at)
    main = [node for node in active_nodes(plant) if node["branch_id"] == 0]
    tallest = max(main, key=lambda node: node["y"])

    # The first weeks remain legible even if the seed is planted in winter.
    desired_height = 0 if age_days * 24 < genes["sprout_hours"] else min(4, 1 + int(age_days // 6))
    changed = False
    if tallest["y"] < desired_height:
        node = add_node(plant, tallest, 0, at)
        if node:
            kind = "shoot" if node["id"] == 1 else "extension"
            text = "一枚小芽探出了土面。" if kind == "shoot" else "主茎又安静地伸长了一小截。"
            record(plant, at, kind, text, node_id=node["id"])
            changed = True

    if age_days >= genes["first_branch_day"] and plant["next_branch_id"] == 1 and len(main) >= 4:
        parent = main[-2]
        dx = -1 if value("first_branch_side") < 0.5 - genes["branch_bias"] else 1
        node = add_node(plant, parent, dx, at, new_branch=True)
        if node:
            record(plant, at, "branch", "第一根侧枝正在形成。", branch_id=node["branch_id"], node_id=node["id"])

    live_tips = tips(plant)
    chance = -math.expm1(-0.10 * genes["growth_speed"] * elapsed_days * environment)
    if not changed and live_tips and age_days >= 4 and value("extend") < chance:
        tip = live_tips[min(int(value("choose_tip") * len(live_tips)), len(live_tips) - 1)]
        branch_length = sum(node["branch_id"] == tip["branch_id"] for node in plant["nodes"])
        limit = 5 + int(random_value(plant["seed"], tip["branch_id"], "branch_length") * 8)
        if tip["branch_id"] and branch_length >= limit:
            tip["state"] = "stopped"
        else:
            dx = 1 if tip["direction"] == "east" else -1 if tip["direction"] == "west" else 0
            if tip["branch_id"] == 0:
                dx = (1 if genes["branch_bias"] > 0 else -1) if value("trunk_bend") < 0.08 else 0
            node = add_node(plant, tip, dx, at)
            if node:
                text = "主茎又安静地伸长了一小截。" if tip["branch_id"] == 0 else "一根侧枝舒展了一点。"
                record(plant, at, "extension", text, node_id=node["id"])

    branch_chance = -math.expm1(-0.014 * genes["branch_density"] * elapsed_days * environment)
    if age_days >= 42 and len(tips(plant)) < 12 and value("branch") < branch_chance:
        has_side_child = {node["parent_id"] for node in plant["nodes"]
                          if node["state"] != "pruned" and node["parent_id"] is not None
                          and plant["nodes"][node["parent_id"]]["branch_id"] != node["branch_id"]}
        candidates = [node for node in active_nodes(plant) if node["y"] >= 3
                      and node["id"] not in has_side_child and node["state"] == "grown"]
        if candidates:
            parent = candidates[min(int(value("branch_parent") * len(candidates)), len(candidates) - 1)]
            dx = -1 if value("branch_side") < 0.5 - genes["branch_bias"] else 1
            node = add_node(plant, parent, dx, at, new_branch=True)
            if node:
                side = "右侧" if dx > 0 else "左侧"
                record(plant, at, "branch", f"{side}多了一根小枝。", branch_id=node["branch_id"], node_id=node["id"])

    fallen = 0
    for leaf in plant["leaves"]:
        if leaf["state"] != "active":
            continue
        leaf_age = (at - parse_time(leaf["born_at"])).total_seconds() / DAY
        rate = 0.008 if season == "autumn" else 0.08 if season == "winter" else 0.0
        if leaf_age >= 45 and value(f"fall:{leaf['id']}") < -math.expm1(-rate * genes["seasonality"] * elapsed_days):
            leaf["state"] = "fallen"
            leaf["fallen_at"] = timestamp(at)
            fallen += 1
    if fallen:
        record(plant, at, "leaf_fall", "一片叶子轻轻落下了。" if fallen == 1 else "几片叶子轻轻落下了。", count=fallen)

    leafy_nodes = {leaf["node_id"] for leaf in plant["leaves"] if leaf["state"] == "active"}
    leaf_candidates = [node for node in tips(plant) if node["id"] != 0 and node["id"] not in leafy_nodes]
    for node in leaf_candidates[:2]:
        first_leaf = not plant["leaves"] and age_days >= 3
        chance = -math.expm1(-0.35 * genes["leaf_density"] * elapsed_days * environment)
        leaf_season = season in ("spring", "summer") or age_days <= 14
        if age_days >= 3 and (first_leaf or (leaf_season and value(f"leaf:{node['id']}") < chance)):
            leaf = {"id": plant["next_leaf_id"], "node_id": node["id"],
                    "side": -1 if value(f"leaf_side:{node['id']}") < 0.5 else 1,
                    "born_at": timestamp(at), "state": "active", "fallen_at": None}
            plant["next_leaf_id"] += 1
            plant["leaves"].append(leaf)
            record(plant, at, "leaf", "一片小叶子展开了。", leaf_id=leaf["id"], node_id=node["id"])


def anniversary(birth: datetime, years: int) -> datetime:
    try:
        return birth.replace(year=birth.year + years)
    except ValueError:
        # February 29 has a February 28 anniversary in ordinary years.
        return birth.replace(year=birth.year + years, day=28)


def update_annual_records(plant: dict, at: datetime) -> None:
    birth = parse_time(plant["birth_time"])
    local_at = at.astimezone(birth.tzinfo)
    completed = local_at.year - birth.year
    if anniversary(birth, completed) > local_at:
        completed -= 1
    start = len(plant["annual_records"])
    if completed <= start:
        return
    counts = {}
    for event in plant["events"]:
        event_at = parse_time(event["at"]).astimezone(birth.tzinfo)
        period = event_at.year - birth.year
        if anniversary(birth, period) > event_at:
            period -= 1
        if start <= period < completed:
            counter = counts.setdefault(period, {"nodes_added": 0, "leaves_opened": 0, "waterings": 0})
            if event["kind"] in ("shoot", "extension", "branch"):
                counter["nodes_added"] += 1
            elif event["kind"] == "leaf":
                counter["leaves_opened"] += 1
            elif event["kind"] == "water":
                counter["waterings"] += 1
    for period in range(start, completed):
        closed_at = anniversary(birth, period + 1)
        plant["annual_records"].append({
            "year": closed_at.year,
            "started_at": timestamp(anniversary(birth, period)),
            "closed_at": timestamp(closed_at),
            **counts.get(period, {"nodes_added": 0, "leaves_opened": 0, "waterings": 0}),
        })


def advance_time(plant: dict, at: datetime) -> AdvanceResult:
    last = parse_time(plant["last_update"])
    if at.tzinfo is None:
        raise ValueError("Time must include a timezone")
    if at < last:
        warnings = plant["warnings"]
        warning = {"at": timestamp(at), "kind": "clock_rollback",
                   "message": "系统时间比上次记录早，植物保持原来的样子。"}
        if not warnings or warnings[-1] != warning:
            warnings.append(warning)
            del warnings[:-64]
        return AdvanceResult(0, [], True)

    birth = parse_time(plant["birth_time"])
    next_at = parse_time(plant["next_growth_time"])
    first_event = len(plant["events"])
    ticks = 0
    previous_tick = parse_time(plant.get("last_growth_time", plant["birth_time"]))
    while next_at <= at:
        if ticks >= MAX_STEPS:
            raise ValueError("这段时间超过了安全推进上限；原存档已保留。")
        plant["tick_index"] += 1
        simulate_step(plant, next_at, (next_at - previous_tick).total_seconds() / DAY)
        previous_tick = next_at
        age = (next_at - birth).total_seconds()
        next_at += timedelta(seconds=interval_seconds(age))
        ticks += 1
    if ticks:
        plant["last_growth_time"] = timestamp(previous_tick)
    plant["next_growth_time"] = timestamp(next_at)
    plant["last_update"] = timestamp(at)
    plant["age_seconds"] = (at - birth).total_seconds()
    update_annual_records(plant, at)
    return AdvanceResult(ticks, plant["events"][first_event:])
