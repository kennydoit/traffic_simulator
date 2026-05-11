"""Configuration loading for the traffic simulator."""

import copy
import json
import os
from typing import Any, Dict

DEFAULT_CONFIG: Dict[str, Any] = {
    "highway": {
        "length_km": 100,
        "num_exits": 10,
        "num_lanes": 2,
    },
    "vehicles": {
        "initial_cars": 50,
        "initial_semis": 20,
        "car_speed_kmh": {"min": 90, "max": 130},
        "semi_speed_kmh": {"min": 70, "max": 100},
    },
    "rush_hour": {
        "morning_start": "07:00",
        "morning_end": "10:00",
        "evening_start": "15:00",
        "evening_end": "19:00",
        "multiplier": 3.0,
        "base_cars_per_minute": 2.0,
        "base_semis_per_minute": 0.5,
    },
    "simulation": {
        "start_time": "00:00",
        "duration_hours": 24,
        "time_step_minutes": 1,
        "image_interval_minutes": 60,
        "report_interval_minutes": 15,
        "output_dir": "output",
        "random_seed": None,
    },
}


def load_config(config_path: str = None) -> Dict[str, Any]:
    """Return a configuration dict, merging *config_path* over the defaults.

    If *config_path* is ``None`` or does not exist the default configuration
    is returned unchanged.
    """
    config = copy.deepcopy(DEFAULT_CONFIG)

    if config_path and os.path.exists(config_path):
        with open(config_path, encoding="utf-8") as fh:
            user_config = json.load(fh)
        config = _deep_merge(config, user_config)

    return config


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge *override* into *base* and return the result."""
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
