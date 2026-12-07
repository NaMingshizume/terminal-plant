import unittest
from datetime import timedelta

from plant.model import create_plant
from plant.structure import add_node, branch_nodes, prune_branch
from tests.test_offline_time import BIRTH


class StructureTests(unittest.TestCase):
    def test_extension_keeps_old_coordinates(self):
        plant = create_plant("小树", BIRTH, 1)
        root = plant["nodes"][0]
        first = add_node(plant, root, 0, BIRTH + timedelta(days=1))
        add_node(plant, first, 1, BIRTH + timedelta(days=2))
        self.assertEqual((root["x"], root["y"]), (0, 0))
        self.assertEqual((first["x"], first["y"]), (0, 1))
        self.assertEqual(root["state"], "grown")

    def test_pruning_keeps_history_and_removes_descendants(self):
        plant = create_plant("小树", BIRTH, 1)
        root = plant["nodes"][0]
        stem = add_node(plant, root, 0, BIRTH)
        branch = add_node(plant, stem, 1, BIRTH, new_branch=True)
        twig = add_node(plant, branch, -1, BIRTH, new_branch=True)
        self.assertEqual(len(branch_nodes(plant, 1, True)), 2)
        self.assertEqual(prune_branch(plant, 1, BIRTH + timedelta(days=1)), 2)
        self.assertEqual(branch["state"], "pruned")
        self.assertEqual(twig["state"], "pruned")
        self.assertEqual(stem["state"], "active")
        with self.assertRaises(ValueError):
            prune_branch(plant, 0, BIRTH)

    def test_duplicate_position_is_rejected(self):
        plant = create_plant("小树", BIRTH, 1)
        root = plant["nodes"][0]
        self.assertIsNotNone(add_node(plant, root, 0, BIRTH))
        self.assertIsNone(add_node(plant, root, 0, BIRTH))
