from __future__ import annotations

import unicodedata

from .structure import active_nodes, branch_nodes
from .season import SEASON_NAMES, season_at
from .utils import parse_time

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8
GLYPHS = {1: "│", 2: "─", 4: "│", 8: "─", 5: "│", 10: "─",
          3: "╰", 6: "╭", 9: "╯", 12: "╮", 7: "├", 11: "┴",
          13: "┤", 14: "┬", 15: "┼"}


def display_width(text: str) -> int:
    return sum(0 if unicodedata.combining(char) else 2 if unicodedata.east_asian_width(char) in "WF" else 1
               for char in text)


def wrap_text(text: str, width: int) -> list[str]:
    lines, line = [], ""
    for char in text:
        if display_width(line + char) > width:
            lines.append(line)
            line = ""
        line += char
    if line or not lines:
        lines.append(line)
    return lines


def centered(text: str, width: int) -> str:
    return " " * max(0, (width - display_width(text)) // 2) + text


def render(plant: dict, width: int = 80, height: int = 20,
           view: str = "root", branch_id: int | None = None,
           message: str = "它只是安静地过了一会儿。", color: bool = False) -> str:
    width, height = max(20, min(width, 200)), max(5, min(height, 100))
    nodes = active_nodes(plant)
    if branch_id is not None:
        nodes = [node for node in branch_nodes(plant, branch_id, True) if node["state"] != "pruned"]
        if not nodes:
            raise ValueError("没有找到这根仍在生长的枝条。")
    by_id = {node["id"]: node for node in plant["nodes"]}
    top = max(node["y"] for node in nodes)
    bottom = 0
    if view == "canopy" or branch_id is not None:
        bottom = max(0, top - height + 1)
    visible_top = min(top + 1, bottom + height - 1)
    if len(plant["nodes"]) == 1:
        visible_top = 2
    center_x = 0
    if view == "canopy" or branch_id is not None:
        focus = [node for node in nodes if node["y"] >= bottom]
        center_x = (min(node["x"] for node in focus) + max(node["x"] for node in focus))
    left = center_x - width // 2
    right = left + width - 1
    cells: dict[tuple[int, int], int] = {}
    ornaments: dict[tuple[int, int], str] = {}

    def connect(first: tuple[int, int], second: tuple[int, int]):
        fx, fy = first
        sx, sy = second
        if sy > fy:
            first_bit, second_bit = UP, DOWN
        elif sy < fy:
            first_bit, second_bit = DOWN, UP
        elif sx > fx:
            first_bit, second_bit = RIGHT, LEFT
        else:
            first_bit, second_bit = LEFT, RIGHT
        for point, bit in ((first, first_bit), (second, second_bit)):
            if left <= point[0] <= right and bottom <= point[1] <= visible_top:
                cells[point] = cells.get(point, 0) | bit

    for node in nodes:
        if node["parent_id"] is None:
            continue
        parent = by_id[node["parent_id"]]
        px, py = parent["x"] * 2, parent["y"]
        nx, ny = node["x"] * 2, node["y"]
        direction = 1 if nx > px else -1
        for x in range(px, nx, direction):
            connect((x, py), (x + direction, py))
        connect((nx, py), (nx, ny))
    selected_ids = {node["id"] for node in nodes}
    for leaf in plant["leaves"]:
        if leaf["state"] != "active" or leaf["node_id"] not in selected_ids:
            continue
        node = by_id[leaf["node_id"]]
        x, y, side = node["x"] * 2, node["y"], leaf["side"]
        position = (x + side * 2, y)
        if position not in cells:
            connect((x, y), (x + side, y))
            connect((x + side, y), position)
            ornaments[position] = "•"
    if len(plant["nodes"]) == 1:
        ornaments[(0, 1)] = "◦"

    diagram = []
    for y in range(visible_top, bottom - 1, -1):
        line = ""
        for x in range(left, right + 1):
            char = ornaments.get((x, y), GLYPHS.get(cells.get((x, y), 0), " "))
            if color and char in "•◦":
                char = "\033[92m" + char + "\033[0m"
            elif color and char != " ":
                char = "\033[38;5;144m" + char + "\033[0m"
            line += char
        diagram.append(line.rstrip())
    if bottom == 0 and branch_id is None:
        offset = -left - 4
        for pot in ("╭───┴───╮", "│       │", "╰───────╯"):
            diagram.append((" " * max(0, offset) + pot)[:width])
        diagram.append(" " * max(0, offset - 2) + "─" * 13)

    title = "Terminal Plant · " + plant["name"]
    lines = wrap_text(title, width) + [""] + diagram + [""]
    day = int(plant["age_seconds"] // 86400) + 1
    state = "正在休眠。" if plant["sleeping"] else "种子在土里安静地待着。" if len(plant["nodes"]) == 1 else "它在按自己的节奏生长。"
    local_at = parse_time(plant["last_update"]).astimezone(parse_time(plant["birth_time"]).tzinfo)
    lines.extend(wrap_text(f"第 {day} 天 · {SEASON_NAMES[season_at(local_at)]} · {state}", width))
    lines.extend(wrap_text(message, width))
    clipped = top > visible_top or bottom > 0 or any(not left + 2 <= node["x"] * 2 <= right - 2 for node in nodes)
    if clipped:
        lines.append("")
        lines.extend(wrap_text("这株植物已超出窗口。可用 --root、--canopy 或 --branch 查看。", width))
    return "\n".join(line.rstrip() for line in lines)
