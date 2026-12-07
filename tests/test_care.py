import copy
import unittest
from datetime import timedelta

from plant.care import set_sleep, water, water_factor
from plant.growth import advance_time
from plant.model import create_plant, validate_plant
from plant.season import growth_factor, season_at
from tests.test_offline_time import BIRTH


class CareTests(unittest.TestCase):
    def test_repeat_watering_does_not_stack(self):
        plant = create_plant("小树", BIRTH, 42)
        water(plant, BIRTH)
        before = copy.deepcopy(plant)
        self.assertIn("微微湿润", water(plant, BIRTH + timedelta(minutes=1)))
        self.assertEqual(plant, before)
        water(plant, BIRTH + timedelta(days=1))
        self.assertLessEqual(water_factor(plant, BIRTH, BIRTH + timedelta(days=6)), 1.3)

    def test_water_expiry_inside_offline_step(self):
        plant = create_plant("小树", BIRTH, 42)
        water(plant, BIRTH)
        self.assertAlmostEqual(water_factor(plant, BIRTH, BIRTH + timedelta(days=10)), 1.15)
        self.assertEqual(water_factor(plant, BIRTH + timedelta(days=6), BIRTH + timedelta(days=7)), 1)

    def test_sleep_and_wake_do_not_catch_up_sleep_growth(self):
        plant = create_plant("小树", BIRTH, 42)
        set_sleep(plant, BIRTH, True)
        advance_time(plant, BIRTH + timedelta(days=100))
        self.assertEqual(len(plant["nodes"]), 1)
        set_sleep(plant, BIRTH + timedelta(days=100), False)
        advance_time(plant, BIRTH + timedelta(days=101))
        self.assertLessEqual(len(plant["nodes"]), 2)
        validate_plant(plant)

    def test_seasons_are_local_and_winter_is_slower(self):
        self.assertEqual([season_at(BIRTH.replace(month=month)) for month in (3, 6, 9, 12)],
                         ["spring", "summer", "autumn", "winter"])
        self.assertLess(growth_factor("winter", 0.8), growth_factor("summer", 0.8))

    def test_leaf_fall_is_saved_and_plant_survives(self):
        birth = BIRTH.replace(month=6, day=1)
        plant = create_plant("小树", birth, 42)
        advance_time(plant, birth + timedelta(days=250))
        self.assertTrue(any(leaf["state"] == "fallen" for leaf in plant["leaves"]))
        self.assertTrue(all(leaf["fallen_at"] for leaf in plant["leaves"] if leaf["state"] == "fallen"))
        self.assertTrue(any(node["state"] == "active" for node in plant["nodes"]))

    def test_leap_year_anniversary(self):
        birth = BIRTH.replace(year=2024, month=2, day=29)
        plant = create_plant("小树", birth, 42)
        advance_time(plant, birth.replace(year=2025, day=28))
        self.assertEqual(len(plant["annual_records"]), 1)
        self.assertEqual(plant["annual_records"][0]["year"], 2025)
