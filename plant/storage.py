from __future__ import annotations

import json
import os
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from .model import InvalidPlant, UnsupportedVersion, validate_plant


class StorageError(RuntimeError):
    pass


def default_data_dir() -> Path:
    override = os.environ.get("TERMINAL_PLANT_DATA_DIR")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))) / "TerminalPlant"
    return Path.home() / ".terminal-plant"


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix="." + path.name + "-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        if os.name != "nt":
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class Store:
    def __init__(self, directory: Path | None = None):
        self.directory = directory or default_data_dir()
        self.active = self.directory / "active" / "plant.json"
        self.backup = self.directory / "active" / "backup.json"
        self.notice = ""

    @contextmanager
    def lock(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / "garden").mkdir(exist_ok=True)
        handle = open(self.directory / ".lock", "a+b")
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        locked = False
        deadline = time.monotonic() + 5
        try:
            while not locked:
                try:
                    handle.seek(0)
                    if os.name == "nt":
                        import msvcrt
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
                except OSError:
                    if time.monotonic() >= deadline:
                        raise StorageError("另一扇窗口正在保存植物，请稍后再试。")
                    time.sleep(0.05)
            yield
        finally:
            if locked:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            handle.close()

    @staticmethod
    def read(path: Path) -> dict:
        result = json.loads(path.read_text(encoding="utf-8"))
        validate_plant(result)
        return result

    def load(self) -> dict | None:
        self.notice = ""
        if not self.active.exists() and not self.backup.exists():
            return None
        try:
            return self.read(self.active)
        except UnsupportedVersion as error:
            raise StorageError(str(error)) from error
        except (OSError, ValueError, InvalidPlant):
            try:
                result = self.read(self.backup)
            except UnsupportedVersion as error:
                raise StorageError(str(error)) from error
            except (OSError, ValueError, InvalidPlant) as error:
                raise StorageError("存档和备份都无法读取。原文件已保留，没有重新种植。") from error
            self.notice = "已从上一份安全备份恢复；损坏的存档会另行保留。"
            return result

    def save(self, plant: dict) -> None:
        validate_plant(plant)
        encoded = (json.dumps(plant, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
        if self.active.exists():
            try:
                self.read(self.active)
            except UnsupportedVersion as error:
                raise StorageError(str(error)) from error
            except (OSError, ValueError, InvalidPlant):
                # Never replace a healthy backup with the damaged primary file.
                damaged = self.active.with_name(f"plant.corrupt-{time.time_ns()}.json")
                atomic_write(damaged, self.active.read_bytes())
            else:
                atomic_write(self.backup, self.active.read_bytes())
        elif not self.backup.exists():
            atomic_write(self.backup, encoded)
        atomic_write(self.active, encoded)
        config = self.directory / "config.json"
        if not config.exists():
            atomic_write(config, b'{"version": 1, "active": "active/plant.json"}\n')
