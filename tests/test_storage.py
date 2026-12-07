import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from plant.model import create_plant
from plant.storage import Store, StorageError


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.store = Store(Path(self.temporary.name))
        self.plant = create_plant("小树", datetime(2026, 10, 6, tzinfo=timezone.utc), 123)

    def test_create_write_restart(self):
        with self.store.lock():
            self.assertIsNone(self.store.load())
            self.store.save(self.plant)
        with Store(self.store.directory).lock():
            self.assertEqual(self.store.load(), self.plant)
        self.assertTrue((self.store.directory / "garden").exists())

    def test_corruption_recovers_and_preserves_backup(self):
        self.store.save(self.plant)
        self.store.active.write_text("broken", encoding="utf-8")
        restored = self.store.load()
        self.assertEqual(restored, self.plant)
        self.store.save(restored)
        self.assertEqual(self.store.read(self.store.backup), self.plant)
        self.assertEqual(len(list(self.store.active.parent.glob("*.corrupt-*.json"))), 1)

    def test_both_bad_do_not_reset(self):
        self.store.save(self.plant)
        self.store.active.write_text("broken", encoding="utf-8")
        self.store.backup.write_text("broken", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()
        self.assertEqual(self.store.active.read_text(encoding="utf-8"), "broken")

    def test_previous_save_is_backup(self):
        self.store.save(self.plant)
        updated = json.loads(json.dumps(self.plant))
        updated["name"] = "时雨"
        self.store.save(updated)
        self.assertEqual(self.store.read(self.store.backup)["name"], "小树")

    def test_interrupted_replace_keeps_valid_primary(self):
        self.store.save(self.plant)
        self.plant["name"] = "时雨"
        with patch("plant.storage.os.replace", side_effect=OSError("simulated power loss")):
            with self.assertRaises(OSError):
                self.store.save(self.plant)
        self.assertEqual(self.store.read(self.store.active)["name"], "小树")
        self.assertEqual(list(self.store.active.parent.glob("*.tmp")), [])

    def test_incomplete_document_recovers(self):
        self.store.save(self.plant)
        self.store.active.write_text('{"version":1}', encoding="utf-8")
        self.assertEqual(self.store.load(), self.plant)

    def test_future_version_is_preserved_without_rolling_back(self):
        self.store.save(self.plant)
        future = dict(self.plant, version=2)
        self.store.active.write_text(json.dumps(future), encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()
        self.assertEqual(json.loads(self.store.active.read_text(encoding="utf-8"))["version"], 2)
