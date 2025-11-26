# core/config.py

from typing import Dict

SLAB_LABELS = ["A", "C", "B", "D"]

DEFAULT_GRID_TARIFFS: Dict[str, float] = {
    "A": 6.84,
    "C": 9.16,
    "B": 6.30,
    "D": 9.46,
}

DEFAULT_SOLAR_RATE = 4.0
DEFAULT_WIND_RATE = 4.0
DEFAULT_BESS_RATE = 6.0
