from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from .care import set_sleep, water
from .events import log_lines, recent_message
from .growth import advance_time
from .model import create_plant
from .renderer import render
from .storage import Store, StorageError
from .structure import branch_nodes, prune_branch
from .utils import now, parse_time


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="plant", description="一株按现实时间生长的终端盆栽。")
    result.add_argument("--data-dir", type=Path, help="存档目录")
    views = result.add_mutually_exclusive_group()
    views.add_argument("--root", action="store_true", help="查看根部和花盆")
    views.add_argument("--canopy", action="store_true", help="查看树冠")
    views.add_argument("--branch", type=int, help="查看指定枝条")
    result.add_argument("--width", type=int, help="字符画宽度")
    result.add_argument("--height", type=int, help="字符画高度")
    result.add_argument("--interactive", action="store_true", help="查看后留在窗口中，可浇水或翻记录")
    commands = result.add_subparsers(dest="command")
    seed = commands.add_parser("seed", help="种下第一株植物")
    seed.add_argument("--name", default="小树")
    seed.add_argument("--seed", type=int, help="可选的固定种子")
    log = commands.add_parser("log", help="查看成长记录")
    log.add_argument("--all", action="store_true", help="显示完整历史")
    commands.add_parser("water", help="轻轻浇一点水")
    inspect = commands.add_parser("inspect", help="查看枝条及其出生记录")
    inspect.add_argument("branch_id", nargs="?", type=int)
    sleep = commands.add_parser("sleep", help="让植物休眠")
    sleep.add_argument("--wake", action="store_true", help="结束休眠")
    commands.add_parser("wake", help="结束休眠")
    prune = commands.add_parser("prune", help="永久修剪一根侧枝及其子枝")
    prune.add_argument("branch_id", type=int)
    prune.add_argument("--yes", action="store_true", help="确认永久修剪")
    return result


def enable_color() -> bool:
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR") is not None:
        return False
    if os.name != "nt":
        return True
    try:
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetStdHandle.argtypes = [wintypes.DWORD]
        kernel.GetStdHandle.restype = wintypes.HANDLE
        kernel.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.GetConsoleMode.restype = wintypes.BOOL
        kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.SetConsoleMode.restype = wintypes.BOOL
        handle = kernel.GetStdHandle(-11 & 0xffffffff)
        mode = wintypes.DWORD()
        return bool(kernel.GetConsoleMode(handle, ctypes.byref(mode))
                    and kernel.SetConsoleMode(handle, mode.value | 4))
    except (OSError, AttributeError):
        return False


def inspect_lines(plant: dict, identifier: int | None) -> list[str]:
    if identifier is None:
        lines = [f"{plant['name']} · 枝条", ""]
        identifiers = sorted({node["branch_id"] for node in plant["nodes"]})
        for branch_id in identifiers:
            nodes = branch_nodes(plant, branch_id)
            first = nodes[0]
            alive = any(node["state"] != "pruned" for node in nodes)
            label = "主干" if branch_id == 0 else "侧枝"
            status = "已修剪，历史仍保留" if not alive else "仍在这里"
            born = parse_time(first["born_at"]).strftime("%Y-%m-%d")
            lines.append(f"  {branch_id} · {label} · {born} · {status}")
        lines.extend(["", "用 inspect <编号> 查看一根枝条。"])
        return lines
    nodes = branch_nodes(plant, identifier)
    if not nodes:
        raise ValueError("没有找到这根枝条。")
    ids = {node["id"] for node in nodes}
    leaves = [leaf for leaf in plant["leaves"] if leaf["node_id"] in ids]
    direction = {"east": "向右", "west": "向左", "up": "向上"}[nodes[0]["direction"]]
    lines = [f"枝条 {identifier}", "",
             "出生：" + parse_time(nodes[0]["born_at"]).strftime("%Y-%m-%d %H:%M"),
             "方向：" + direction]
    lines.append("第一片叶：" + (parse_time(leaves[0]["born_at"]).strftime("%Y-%m-%d") if leaves else "尚未展开"))
    if all(node["state"] == "pruned" for node in nodes):
        lines.append("这根枝条已修剪，它的记录仍保留在这里。")
    return lines


def execute(args: argparse.Namespace, color: bool = False) -> tuple[int, dict | None]:
    store = Store(args.data_dir)
    try:
        with store.lock():
            plant = store.load()
            if plant is None:
                plant = create_plant(getattr(args, "name", "小树"), now(), getattr(args, "seed", None))
                store.save(plant)
            elif args.command == "seed":
                print("花盆里已经有一株植物；它的历史已保留。")
            outcome = advance_time(plant, now())
            action_at = parse_time(plant["last_update"])
            message = recent_message(outcome.events)
            if args.command == "seed" and len(plant["nodes"]) == 1:
                message = "一粒种子住进了花盆。慢慢来就好。"
            elif args.command == "water":
                message = water(plant, action_at)
            elif args.command in ("sleep", "wake"):
                sleeping = args.command == "sleep" and not args.wake
                message = set_sleep(plant, action_at, sleeping)
            elif args.command == "prune":
                if args.yes:
                    prune_branch(plant, args.branch_id, action_at)
                    from .events import record
                    message = "一根侧枝被轻轻剪下，花盆里留下了新的空隙。"
                    record(plant, action_at, "prune", message, branch_id=args.branch_id)
                else:
                    # Merely typing prune does not discard part of the plant.
                    inspect_lines(plant, args.branch_id)
                    message = f"修剪是永久的。确认后使用：prune {args.branch_id} --yes"
            store.save(plant)
            if store.notice:
                print(store.notice)
            if outcome.clock_warning:
                print("系统时间比上次记录早，植物保持原来的样子。")
            if args.command == "log":
                print(f"{plant['name']} · 成长记录\n")
                print("\n".join(log_lines(plant, None if args.all else 12)))
            elif args.command == "inspect":
                print("\n".join(inspect_lines(plant, args.branch_id)))
            else:
                size = shutil.get_terminal_size((80, 30))
                print(render(plant, args.width or size.columns, args.height or max(6, size.lines - 11),
                             view="canopy" if args.canopy else "root", branch_id=args.branch,
                             message=message, color=color))
        return 0, plant
    except (StorageError, OSError, ValueError) as error:
        print(f"无法打开盆栽：{error}", file=sys.stderr)
        return 1, None


def interactive(args: argparse.Namespace, plant: dict | None, color: bool) -> None:
    if plant is None:
        try:
            input("\n按回车关闭。")
        except (EOFError, KeyboardInterrupt):
            pass
        return
    print("\n回车关闭 · w 浇水 · l 记录 · r 再看看")
    print("i 枝条 · s 休眠/唤醒 · c 树冠 · h 帮助")
    while True:
        try:
            selection = input("\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if selection in ("", "q", "quit", "exit"):
            return
        if selection in ("h", "help"):
            print("w 浇水；l 最近记录；log --all 完整记录；i 枝条列表；inspect 编号 看一根枝条。")
            print("s 休眠或唤醒；r 看根部；c 看树冠；branch 编号 看一根枝条；prune 编号 修剪。")
            print("你随时可以关闭窗口。它不需要每天浇水，也不会因为你离开而死去。")
            continue
        commands = {"w": ["water"], "water": ["water"], "l": ["log"],
                    "log": ["log"], "log --all": ["log", "--all"], "i": ["inspect"],
                    "inspect": ["inspect"], "r": ["--root"], "c": ["--canopy"],
                    "s": ["wake"] if plant["sleeping"] else ["sleep"],
                    "sleep": ["sleep"], "wake": ["wake"]}
        operation = commands.get(selection)
        parts = selection.split()
        if operation is None and len(parts) == 2 and parts[0] in ("inspect", "branch", "prune"):
            try:
                identifier = int(parts[1])
            except ValueError:
                print("枝条编号应是一个整数。")
                continue
            operation = ["--branch", str(identifier)] if parts[0] == "branch" else [parts[0], str(identifier)]
            if parts[0] == "prune":
                try:
                    confirmation = input(f"永久修剪侧枝 {identifier} 及其子枝。输入编号 {identifier} 确认：").strip()
                except (EOFError, KeyboardInterrupt):
                    return
                if confirmation != str(identifier):
                    print("这根枝条留在原处。")
                    continue
                operation.append("--yes")
        if operation is None:
            print("输入 h 看操作说明，或直接回车关闭。")
            continue
        arguments = ["--data-dir", str(args.data_dir or Store().directory)]
        if args.width:
            arguments += ["--width", str(args.width)]
        if args.height:
            arguments += ["--height", str(args.height)]
        print()
        code, latest = execute(parser().parse_args(arguments + operation), color)
        if code == 0 and latest is not None:
            plant = latest


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args(argv)
    color = enable_color()
    try:
        code, plant = execute(args, color)
        if args.interactive:
            interactive(args, plant, color)
        return code
    except KeyboardInterrupt:
        print()
        return 0
