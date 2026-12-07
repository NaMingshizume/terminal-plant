import io
import tempfile
import unittest
import subprocess
import sys
from datetime import timedelta
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from plant.cli import main
from plant.growth import advance_time
from plant.model import create_plant
from plant.storage import Store
from tests.test_offline_time import BIRTH


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def invoke(self, *arguments):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output), patch("plant.cli.now", return_value=BIRTH):
            result = main(["--data-dir", str(self.directory), *arguments])
        return result, output.getvalue()

    def test_seed_view_log_and_no_replacement(self):
        code, output = self.invoke("seed", "--name", "时雨", "--seed", "42")
        self.assertEqual(code, 0)
        self.assertIn("时雨", output)
        original_id = Store(self.directory).load()["id"]
        self.invoke("seed", "--seed", "99")
        self.assertEqual(Store(self.directory).load()["id"], original_id)
        self.assertIn("一粒种子", self.invoke("log")[1])
        self.assertIn("╰───────╯", self.invoke()[1])

    def test_broken_files_are_reported_without_reset(self):
        self.invoke("seed")
        store = Store(self.directory)
        store.active.write_text("broken", encoding="utf-8")
        store.backup.write_text("broken", encoding="utf-8")
        code, output = self.invoke()
        self.assertEqual(code, 1)
        self.assertIn("没有重新种植", output)

    def test_water_sleep_wake_and_interactive_exit(self):
        self.invoke("seed")
        self.assertIn("深了一点", self.invoke("water")[1])
        self.assertIn("微微湿润", self.invoke("water")[1])
        self.invoke("sleep")
        self.assertTrue(Store(self.directory).load()["sleeping"])
        self.invoke("sleep", "--wake")
        self.assertFalse(Store(self.directory).load()["sleeping"])
        with patch("builtins.input", side_effect=["w", "l", "s", "s", "i", ""]):
            self.assertEqual(self.invoke("--interactive")[0], 0)
        self.assertFalse(Store(self.directory).load()["sleeping"])

    def test_prune_requires_explicit_confirmation(self):
        plant = create_plant("小树", BIRTH, 42)
        advance_time(plant, BIRTH + timedelta(days=42))
        Store(self.directory).save(plant)
        self.assertIn("永久", self.invoke("prune", "1")[1])
        self.assertFalse(any(node["state"] == "pruned" for node in Store(self.directory).load()["nodes"]))
        self.assertEqual(self.invoke("prune", "1", "--yes")[0], 0)
        self.assertTrue(any(node["state"] == "pruned" for node in Store(self.directory).load()["nodes"]))
        self.assertIn("已修剪", self.invoke("inspect", "1")[1])

    def test_two_processes_share_one_plant(self):
        command = [sys.executable, "-B", "-m", "plant", "--data-dir", str(self.directory), "seed"]
        processes = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
        for process in processes:
            output, error = process.communicate(timeout=15)
            self.assertEqual(process.returncode, 0, (output, error))
        plant = Store(self.directory).load()
        self.assertEqual(sum(event["kind"] == "seed" for event in plant["events"]), 1)
        self.assertEqual(plant["tick_index"], 0)
