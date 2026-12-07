import copy
import unittest
from datetime import datetime, timedelta, timezone

from plant.growth import DAY, MAX_STEPS, advance_time
from plant.model import create_plant, validate_plant

BIRTH = datetime(2026, 10, 6, 22, tzinfo=timezone(timedelta(hours=8)))


class TimeTests(unittest.TestCase):
    def test_required_intervals(self):
        for hours in (1, 24, 24 * 7, 24 * 30, 24 * 365):
            with self.subTest(hours=hours):
                plant = create_plant("小树", BIRTH, 51)
                result = advance_time(plant, BIRTH + timedelta(hours=hours))
                self.assertEqual(plant["age_seconds"], hours * 3600)
                self.assertLess(result.ticks, MAX_STEPS)
                validate_plant(plant)

    def test_fractional_time_is_not_lost(self):
        daily = create_plant("小树", BIRTH, 51)
        once = copy.deepcopy(daily)
        for hour in range(1, 25):
            advance_time(daily, BIRTH + timedelta(hours=hour))
        advance_time(once, BIRTH + timedelta(days=1))
        self.assertEqual(daily, once)

    def test_clock_rollback_does_not_regrow_elapsed_time(self):
        plant = create_plant("小树", BIRTH, 51)
        advance_time(plant, BIRTH + timedelta(days=7))
        before = copy.deepcopy(plant)
        result = advance_time(plant, BIRTH + timedelta(days=1))
        self.assertTrue(result.clock_warning)
        self.assertEqual(plant["last_update"], before["last_update"])
        self.assertEqual(plant["age_seconds"], before["age_seconds"])
        self.assertEqual(plant["nodes"], before["nodes"])
        self.assertEqual(advance_time(plant, BIRTH + timedelta(days=7)).ticks, 0)

    def test_one_year_matches_daily_visits(self):
        daily = create_plant("小树", BIRTH, 77)
        once = copy.deepcopy(daily)
        for day in range(1, 366):
            advance_time(daily, BIRTH + timedelta(days=day))
        advance_time(once, BIRTH + timedelta(days=365))
        self.assertEqual(daily, once)

    def test_twenty_years_are_bounded(self):
        plant = create_plant("小树", BIRTH, 77)
        result = advance_time(plant, BIRTH + timedelta(days=20 * 365))
        self.assertLess(result.ticks, 1500)
        validate_plant(plant)
