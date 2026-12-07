from __future__ import annotations

import math
import secrets
import uuid
from datetime import datetime, timedelta

from .genetics import create_genetics
from .utils import parse_time, timestamp

SCHEMA_VERSION = 1


class InvalidPlant(ValueError):
    pass


class UnsupportedVersion(InvalidPlant):
    pass


def create_plant(name: str, at: datetime, seed: int | None = None) -> dict:
    seed = secrets.randbits(63) if seed is None else seed
    born = timestamp(at)
    return {
        "version": SCHEMA_VERSION,
        "simulation_version": 1,
        "id": str(uuid.uuid4()),
        "name": name,
        "species": "procedural_tree",
        "seed": seed,
        "birth_time": born,
        "last_update": born,
        "age_seconds": 0.0,
        "tick_index": 0,
        "next_growth_time": timestamp(at + timedelta(hours=6)),
        "genetics": create_genetics(seed),
        "nodes": [{"id": 0, "parent_id": None, "branch_id": 0, "x": 0,
                   "y": 0, "direction": "up", "born_at": born,
                   "thickness": 1, "state": "active"}],
        "leaves": [],
        "flowers": [],
        "next_node_id": 1,
        "next_branch_id": 1,
        "next_leaf_id": 1,
        "sleeping": False,
        "environment_memory": {"water_history": [], "season_history": [],
                               "dormancy_history": [], "recent_growth": []},
        "annual_records": [],
        "events": [{"index": 0, "at": born, "kind": "seed",
                    "message": "一粒种子住进了花盆。"}],
        "warnings": [],
    }


def validate_plant(plant: dict) -> None:
    try:
        if not isinstance(plant, dict):
            raise ValueError("Invalid document")
        if "version" in plant and plant["version"] != SCHEMA_VERSION:
            raise UnsupportedVersion("不支持的存档版本；原文件已保留，请使用对应版本的程序。")
        if "version" not in plant:
            raise ValueError("Missing schema version")
        if plant.get("simulation_version") != 1:
            if "simulation_version" in plant:
                raise UnsupportedVersion("不支持的生长模型版本；原文件已保留。")
            raise ValueError("Missing simulation version")
        uuid.UUID(plant["id"])
        if not isinstance(plant["seed"], int) or not isinstance(plant["name"], str):
            raise ValueError("Invalid identity")
        birth = parse_time(plant["birth_time"])
        last = parse_time(plant["last_update"])
        if last < birth or parse_time(plant["next_growth_time"]) <= last:
            raise ValueError("Invalid time cursor")
        if not math.isfinite(plant["age_seconds"]) or plant["age_seconds"] < 0:
            raise ValueError("Invalid age")
        if not isinstance(plant["tick_index"], int) or plant["tick_index"] < 0:
            raise ValueError("Invalid event cursor")
        for key in ("nodes", "leaves", "flowers", "events", "annual_records", "warnings"):
            if not isinstance(plant[key], list):
                raise ValueError("Invalid collection")
        if not isinstance(plant["sleeping"], bool):
            raise ValueError("Invalid dormancy")
        for key in ("water_history", "season_history", "dormancy_history", "recent_growth"):
            if not isinstance(plant["environment_memory"][key], list):
                raise ValueError("Invalid environment memory")
        gene_keys = create_genetics(plant["seed"])
        if set(plant["genetics"]) != set(gene_keys):
            raise ValueError("Incomplete genetics")
        for key, default in gene_keys.items():
            value = plant["genetics"][key]
            if isinstance(default, (float, int)) and (not isinstance(value, (float, int)) or not math.isfinite(value)):
                raise ValueError("Invalid gene")
        node_ids = set()
        for position, node in enumerate(plant["nodes"]):
            if not isinstance(node["id"], int) or node["id"] != position:
                raise ValueError("Duplicate node")
            if node["parent_id"] is not None and node["parent_id"] not in node_ids:
                raise ValueError("Invalid parent")
            if not all(isinstance(node[key], int) for key in ("x", "y", "branch_id")):
                raise ValueError("Invalid coordinates")
            if node["y"] < 0 or node["branch_id"] < 0 or node["direction"] not in ("up", "east", "west"):
                raise ValueError("Invalid direction")
            if node["state"] not in ("active", "grown", "stopped", "pruned"):
                raise ValueError("Invalid node state")
            if not birth <= parse_time(node["born_at"]) <= last:
                raise ValueError("Invalid node birth")
            node_ids.add(node["id"])
            if node["parent_id"] is not None:
                parent = plant["nodes"][node["parent_id"]]
                if node["y"] != parent["y"] + 1 or abs(node["x"] - parent["x"]) > 1:
                    raise ValueError("Disconnected structure")
        if not plant["nodes"] or plant["nodes"][0]["id"] != 0 or plant["nodes"][0]["parent_id"] is not None:
            raise ValueError("Missing root")
        leaf_ids = set()
        for position, leaf in enumerate(plant["leaves"], 1):
            if leaf["id"] != position or leaf["node_id"] not in node_ids or leaf["side"] not in (-1, 1):
                raise ValueError("Invalid leaf")
            if leaf["state"] not in ("active", "fallen", "pruned"):
                raise ValueError("Invalid leaf state")
            if not birth <= parse_time(leaf["born_at"]) <= last:
                raise ValueError("Invalid leaf birth")
            if leaf["state"] != "active" and not parse_time(leaf["born_at"]) <= parse_time(leaf["fallen_at"]) <= last:
                raise ValueError("Invalid leaf fall")
            leaf_ids.add(leaf["id"])
        if plant["next_node_id"] <= max(node_ids) or plant["next_leaf_id"] <= max(leaf_ids, default=0):
            raise ValueError("Invalid ID cursor")
        if plant["next_branch_id"] <= max(node["branch_id"] for node in plant["nodes"]):
            raise ValueError("Invalid branch cursor")
        for position, event in enumerate(plant["events"]):
            if event["index"] != position or not isinstance(event["kind"], str):
                raise ValueError("Invalid event index")
            if not isinstance(event["message"], str) or not birth <= parse_time(event["at"]) <= last:
                raise ValueError("Invalid event")
        for value in plant["environment_memory"]["water_history"]:
            if not birth <= parse_time(value) <= last:
                raise ValueError("Invalid water history")
    except InvalidPlant:
        raise
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise InvalidPlant("存档结构不完整或已损坏。") from error
