"""Tests for the simulation engine, configuration loader, and reporters."""

import copy
import os
import tempfile
from datetime import datetime

import pytest

from traffic_simulator.config import DEFAULT_CONFIG, load_config
from traffic_simulator.reporter import TrafficReporter
from traffic_simulator.simulation import SimulationState, TrafficSimulation
from traffic_simulator.vehicle import VehicleType


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _short_config(**overrides):
    """Return a config suitable for fast unit tests (1-hour simulation)."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    cfg["simulation"]["duration_hours"] = 1
    cfg["simulation"]["time_step_minutes"] = 5
    cfg["simulation"]["image_interval_minutes"] = 30
    cfg["simulation"]["report_interval_minutes"] = 15
    cfg["simulation"]["random_seed"] = 42
    cfg["vehicles"]["initial_cars"] = 10
    cfg["vehicles"]["initial_semis"] = 5
    for k, v in overrides.items():
        cfg["simulation"][k] = v
    return cfg


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def test_load_config_returns_defaults_when_no_file():
    cfg = load_config(None)
    assert cfg["highway"]["length_km"] == 100
    assert cfg["vehicles"]["initial_cars"] == 50
    assert cfg["rush_hour"]["multiplier"] == 3.0


def test_load_config_overrides_from_file(tmp_path):
    import json

    custom = {"highway": {"length_km": 200}, "vehicles": {"initial_cars": 5}}
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(custom))
    cfg = load_config(str(path))
    assert cfg["highway"]["length_km"] == 200
    assert cfg["vehicles"]["initial_cars"] == 5
    # Unmentioned keys should still have default values
    assert cfg["rush_hour"]["multiplier"] == 3.0


def test_load_config_nonexistent_file_returns_defaults():
    cfg = load_config("/does/not/exist.json")
    assert cfg["highway"]["num_exits"] == 10


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------


def test_initial_vehicle_count():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    assert len(sim.vehicles) == 15  # 10 cars + 5 semis


def test_simulation_runs_without_error():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.run()
    assert len(sim.report_records) > 0
    assert len(sim.image_snapshots) > 0


def test_report_interval_count():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.run()
    # 1 hour / 15-min intervals = 4 records + 1 final
    assert len(sim.report_records) >= 5


def test_image_snapshot_count():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.run()
    # 1 hour / 30-min intervals = 2 snapshots + 1 final
    assert len(sim.image_snapshots) >= 3


def test_is_rush_hour_morning():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.current_time = datetime(2024, 1, 1, 8, 0)
    assert sim.is_rush_hour() is True


def test_is_rush_hour_evening():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.current_time = datetime(2024, 1, 1, 17, 0)
    assert sim.is_rush_hour() is True


def test_not_rush_hour_midday():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.current_time = datetime(2024, 1, 1, 12, 0)
    assert sim.is_rush_hour() is False


def test_not_rush_hour_night():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.current_time = datetime(2024, 1, 1, 2, 0)
    assert sim.is_rush_hour() is False


def test_spawn_rate_higher_during_rush():
    cfg = _short_config()
    sim = TrafficSimulation(cfg)

    sim.current_time = datetime(2024, 1, 1, 12, 0)  # non-rush
    base_cars, base_semis = sim.get_spawn_rates()

    sim.current_time = datetime(2024, 1, 1, 8, 0)   # morning rush
    rush_cars, rush_semis = sim.get_spawn_rates()

    assert rush_cars > base_cars
    assert rush_semis > base_semis


def test_spawn_rate_multiplier_applied_correctly():
    cfg = _short_config()
    mult = cfg["rush_hour"]["multiplier"]
    sim = TrafficSimulation(cfg)

    sim.current_time = datetime(2024, 1, 1, 12, 0)
    base_cars, base_semis = sim.get_spawn_rates()

    sim.current_time = datetime(2024, 1, 1, 8, 0)
    rush_cars, rush_semis = sim.get_spawn_rates()

    assert rush_cars == pytest.approx(base_cars * mult)
    assert rush_semis == pytest.approx(base_semis * mult)


def test_simulation_state_counts():
    from traffic_simulator.vehicle import Vehicle, VehicleType

    vehicles = [
        Vehicle(VehicleType.CAR, 0, 10.0, 100.0),
        Vehicle(VehicleType.CAR, 1, 20.0, 110.0),
        Vehicle(VehicleType.SEMI, 0, 30.0, 80.0),
    ]
    state = SimulationState(datetime(2024, 1, 1, 8, 0), vehicles)
    assert state.num_cars == 2
    assert state.num_semis == 1
    assert state.total == 3


def test_reproducible_simulation():
    cfg1 = _short_config()
    cfg2 = _short_config()
    sim1 = TrafficSimulation(cfg1)
    sim2 = TrafficSimulation(cfg2)
    sim1.run()
    sim2.run()
    totals1 = [r.total for r in sim1.report_records]
    totals2 = [r.total for r in sim2.report_records]
    assert totals1 == totals2


# ---------------------------------------------------------------------------
# Reporter
# ---------------------------------------------------------------------------


def test_generate_csv(tmp_path):
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.run()

    reporter = TrafficReporter(cfg)
    csv_path = str(tmp_path / "report.csv")
    reporter.generate_csv(sim.report_records, csv_path)

    assert os.path.exists(csv_path)
    with open(csv_path) as fh:
        lines = fh.readlines()
    # Header + at least one data row
    assert len(lines) >= 2
    assert "Time" in lines[0]


def test_generate_text_report(tmp_path):
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.run()

    reporter = TrafficReporter(cfg)
    txt_path = str(tmp_path / "report.txt")
    reporter.generate_text_report(sim.report_records, txt_path)

    assert os.path.exists(txt_path)
    content = open(txt_path).read()
    assert "HIGHWAY TRAFFIC SIMULATION REPORT" in content
    assert "Peak traffic" in content


def test_generate_chart(tmp_path):
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.run()

    reporter = TrafficReporter(cfg)
    chart_path = str(tmp_path / "chart.png")
    reporter.generate_chart(sim.report_records, chart_path)

    assert os.path.exists(chart_path)
    assert os.path.getsize(chart_path) > 0


def test_generate_all_creates_three_files(tmp_path):
    cfg = _short_config()
    sim = TrafficSimulation(cfg)
    sim.run()

    reporter = TrafficReporter(cfg)
    reporter.generate_all(sim.report_records, str(tmp_path))

    assert (tmp_path / "traffic_report.csv").exists()
    assert (tmp_path / "traffic_report.txt").exists()
    assert (tmp_path / "traffic_chart.png").exists()
