"""The seed fixes a plant's tendencies for its whole lifetime."""

import hashlib


def random_value(seed: int, index: int, label: str) -> float:
    data = f"terminal-plant-v1:{seed}:{index}:{label}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(data).digest()[:8], "big") / 2**64


def create_genetics(seed: int) -> dict:
    value = lambda label: random_value(seed, 0, "gene:" + label)
    return {
        "branch_bias": value("branch_bias") * 0.7 - 0.35,
        "branch_density": 0.3 + value("branch_density") * 0.5,
        "branch_angle": 0.4 + value("branch_angle") * 0.4,
        "leaf_density": 0.5 + value("leaf_density") * 0.4,
        "growth_speed": 0.35 + value("growth_speed") * 0.3,
        "verticality": 0.6 + value("verticality") * 0.3,
        "seasonality": 0.3 + value("seasonality") * 0.5,
        "flower_probability": 0.02 + value("flower_probability") * 0.03,
        "symmetry": value("symmetry"),
        "growth_style": "quiet_tree",
        "lifespan_style": "perennial",
        "sprout_hours": 24 + int(value("sprout_hours") * 36),
        "first_branch_day": 20 + int(value("first_branch_day") * 16),
    }
