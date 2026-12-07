import copy
import unittest
from datetime import timedelta

from plant.growth import advance_time
from plant.model import create_plant
from plant.renderer import display_width, render
from tests.test_offline_time import BIRTH


class RendererTests(unittest.TestCase):
    def test_required_widths_all_ages(self):
        for width in (40, 80, 120):
            for days in (0, 4, 78, 365, 365 * 20):
                with self.subTest(width=width, days=days):
                    plant = create_plant("小树", BIRTH, 42)
                    advance_time(plant, BIRTH + timedelta(days=days))
                    for view in ("root", "canopy"):
                        rendered = render(plant, width, 15, view=view)
                        self.assertTrue(all(display_width(line) <= width for line in rendered.splitlines()))
                        self.assertIn("第", rendered)

    def test_render_never_changes_history_or_scales_coordinates(self):
        plant = create_plant("小树", BIRTH, 42)
        advance_time(plant, BIRTH + timedelta(days=365 * 10))
        before = copy.deepcopy(plant)
        self.assertIn("超出窗口", render(plant, 40, 6))
        render(plant, 80, 30, view="canopy")
        self.assertEqual(plant, before)

    def test_seed_and_leaf_are_visible(self):
        plant = create_plant("小树", BIRTH, 42)
        self.assertIn("◦", render(plant))
        self.assertIn("╰───────╯", render(plant))
        advance_time(plant, BIRTH + timedelta(days=4))
        self.assertIn("•", render(plant))

    def test_branch_view_and_missing_branch(self):
        plant = create_plant("小树", BIRTH, 42)
        advance_time(plant, BIRTH + timedelta(days=78))
        self.assertTrue(render(plant, branch_id=1))
        with self.assertRaises(ValueError):
            render(plant, branch_id=999)
