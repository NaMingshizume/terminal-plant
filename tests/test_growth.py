import copy
import json
import unittest
from datetime import timedelta

from plant.care import water
from plant.growth import advance_time
from plant.model import create_plant, validate_plant
from tests.test_offline_time import BIRTH


class GrowthTests(unittest.TestCase):
    def test_stages_sprout_stem_then_branch(self):
        plant = create_plant("小树", BIRTH, 42)
        advance_time(plant, BIRTH + timedelta(hours=1))
        self.assertEqual(len(plant["nodes"]), 1)
        advance_time(plant, BIRTH + timedelta(days=3))
        self.assertGreaterEqual(len(plant["nodes"]), 2)
        self.assertGreaterEqual(len(plant["leaves"]), 1)
        advance_time(plant, BIRTH + timedelta(days=14))
        self.assertEqual(plant["next_branch_id"], 1)
        advance_time(plant, BIRTH + timedelta(days=42))
        self.assertGreater(plant["next_branch_id"], 1)
        validate_plant(plant)

    def test_old_structure_and_genetics_are_immutable(self):
        plant = create_plant("小树", BIRTH, 42)
        advance_time(plant, BIRTH + timedelta(days=30))
        old = [(node["id"], node["parent_id"], node["x"], node["y"], node["born_at"]) for node in plant["nodes"]]
        genes = copy.deepcopy(plant["genetics"])
        advance_time(plant, BIRTH + timedelta(days=365))
        current = [(node["id"], node["parent_id"], node["x"], node["y"], node["born_at"]) for node in plant["nodes"]]
        self.assertEqual(current[:len(old)], old)
        self.assertEqual(plant["genetics"], genes)

    def test_seed_and_history_survive_json_restart(self):
        plant = create_plant("小树", BIRTH, 42)
        advance_time(plant, BIRTH + timedelta(days=30))
        restarted = json.loads(json.dumps(plant))
        advance_time(plant, BIRTH + timedelta(days=365))
        advance_time(restarted, BIRTH + timedelta(days=365))
        self.assertEqual(plant, restarted)

    def test_sleep_records_time_without_structure_changes(self):
        plant = create_plant("小树", BIRTH, 42)
        plant["sleeping"] = True
        advance_time(plant, BIRTH + timedelta(days=365))
        self.assertEqual(len(plant["nodes"]), 1)
        self.assertEqual(plant["age_seconds"], 365 * 86400)

    def test_same_care_history_matches_sparse_visits(self):
        daily = create_plant("小树", BIRTH, 42)
        sparse = copy.deepcopy(daily)
        watering_days = (1, 10, 90)
        for day in range(1, 366):
            advance_time(daily, BIRTH + timedelta(days=day))
            if day in watering_days:
                water(daily, BIRTH + timedelta(days=day))
        for day in watering_days:
            advance_time(sparse, BIRTH + timedelta(days=day))
            water(sparse, BIRTH + timedelta(days=day))
        advance_time(sparse, BIRTH + timedelta(days=365))
        self.assertEqual(daily, sparse)
