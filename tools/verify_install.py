"""Launch the real desktop entry point without changing the clock or watering."""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

root = Path(__file__).resolve().parents[1]
active = root / "data" / "active" / "plant.json"
before = json.loads(active.read_text(encoding="utf-8"))
result = subprocess.run(
    [os.environ["ComSpec"], "/d", "/c", str(root / "Start Plant.cmd")],
    input="\n", capture_output=True, encoding="utf-8", cwd=root.parent, timeout=15)
if result.returncode != 0 or "回车关闭" not in result.stdout or "╰───────╯" not in result.stdout:
    raise RuntimeError((result.returncode, result.stdout, result.stderr))
after = json.loads(active.read_text(encoding="utf-8"))
if any(before[key] != after[key] for key in ("id", "seed", "birth_time", "genetics")):
    raise RuntimeError("The desktop entry point replaced the plant")
print(result.stdout)
print("PASS: desktop launcher runs from another folder, keeps the window interactive, and preserves plant identity.")
