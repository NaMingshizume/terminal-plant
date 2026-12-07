from datetime import datetime

SEASON_NAMES = {"spring": "春", "summer": "夏", "autumn": "秋", "winter": "冬"}


def season_at(at: datetime) -> str:
    if at.month in (3, 4, 5):
        return "spring"
    if at.month in (6, 7, 8):
        return "summer"
    if at.month in (9, 10, 11):
        return "autumn"
    return "winter"


def growth_factor(season: str, strength: float) -> float:
    base = {"spring": 1.15, "summer": 1.0, "autumn": 0.5, "winter": 0.15}[season]
    return 1 + (base - 1) * strength
