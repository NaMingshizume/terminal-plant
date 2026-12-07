"""Persistent integer coordinates; pruning leaves historical tombstones."""

from datetime import datetime

from .utils import timestamp


def active_nodes(plant: dict) -> list[dict]:
    return [node for node in plant["nodes"] if node["state"] != "pruned"]


def tips(plant: dict) -> list[dict]:
    return [node for node in plant["nodes"] if node["state"] == "active"]


def add_node(plant: dict, parent: dict, dx: int, at: datetime,
             new_branch: bool = False) -> dict | None:
    x, y = parent["x"] + dx, parent["y"] + 1
    if parent["state"] == "pruned" or any(
            node["x"] == x and node["y"] == y for node in active_nodes(plant)):
        return None
    branch_id = plant["next_branch_id"] if new_branch else parent["branch_id"]
    node = {"id": plant["next_node_id"], "parent_id": parent["id"],
            "branch_id": branch_id, "x": x, "y": y,
            "direction": "east" if dx > 0 else "west" if dx < 0 else "up",
            "born_at": timestamp(at), "thickness": 1, "state": "active"}
    plant["next_node_id"] += 1
    if new_branch:
        plant["next_branch_id"] += 1
    else:
        parent["state"] = "grown"
    plant["nodes"].append(node)
    return node


def branch_nodes(plant: dict, branch_id: int, descendants: bool = False) -> list[dict]:
    selected = {node["id"] for node in plant["nodes"] if node["branch_id"] == branch_id}
    if descendants:
        for node in plant["nodes"]:
            if node["parent_id"] in selected:
                selected.add(node["id"])
    return [node for node in plant["nodes"] if node["id"] in selected]


def prune_branch(plant: dict, branch_id: int, at: datetime) -> int:
    if branch_id == 0:
        raise ValueError("主干留在花盆里；请选择一根侧枝。")
    nodes = [node for node in branch_nodes(plant, branch_id, True) if node["state"] != "pruned"]
    if not nodes:
        raise ValueError("没有找到这根仍在生长的侧枝。")
    identifiers = {node["id"] for node in nodes}
    for node in nodes:
        node["state"] = "pruned"
        node["pruned_at"] = timestamp(at)
    for leaf in plant["leaves"]:
        if leaf["node_id"] in identifiers and leaf["state"] == "active":
            leaf["state"] = "pruned"
            leaf["fallen_at"] = timestamp(at)
    return len(nodes)
