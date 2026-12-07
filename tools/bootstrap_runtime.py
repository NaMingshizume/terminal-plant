"""Build a self-contained Windows stdlib runtime from an existing CPython."""

import argparse
import shutil
import sys
import zipfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    target = root / ".runtime"
    target.mkdir(exist_ok=True)
    for name in ("python.exe", "python312.dll", "python3.dll", "vcruntime140.dll",
                 "vcruntime140_1.dll", "LICENSE.txt"):
        shutil.copy2(args.source / name, target / name)
    shutil.copytree(args.source / "DLLs", target / "DLLs", dirs_exist_ok=True)
    excluded = {"site-packages", "__pycache__", "test", "tests", "idlelib", "tkinter",
                "turtledemo", "ensurepip"}
    with zipfile.ZipFile(target / "python312.zip", "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((args.source / "Lib").rglob("*.py")):
            relative = path.relative_to(args.source / "Lib")
            if any(part in excluded for part in relative.parts):
                continue
            compression = zipfile.ZIP_STORED if relative.parts[0] == "encodings" else zipfile.ZIP_DEFLATED
            archive.write(path, relative.as_posix(), compress_type=compression)
    (target / "python312._pth").write_text("DLLs\npython312.zip\n..\n", encoding="ascii")
    size = sum(path.stat().st_size for path in target.rglob("*") if path.is_file())
    print(f"Portable CPython {sys.version.split()[0]}: {size / 1024**2:.1f} MiB")


if __name__ == "__main__":
    main()
