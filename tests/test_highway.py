"""Tests for the Highway class."""

import random

from traffic_simulator.highway import Exit, Highway


def _rng(seed=42):
    return random.Random(seed)


def test_exit_count():
    hw = Highway(length_km=100, num_exits=5, num_lanes=2, rng=_rng())
    assert len(hw.exits) == 5


def test_exit_positions_within_highway():
    hw = Highway(length_km=100, num_exits=10, num_lanes=2, rng=_rng())
    for exit_obj in hw.exits:
        assert 0 < exit_obj.position_km < 100


def test_exit_positions_sorted_ascending():
    hw = Highway(length_km=100, num_exits=10, num_lanes=2, rng=_rng())
    positions = hw.get_exit_positions()
    assert positions == sorted(positions)


def test_get_exit_positions_returns_floats():
    hw = Highway(length_km=200, num_exits=4, num_lanes=3, rng=_rng())
    positions = hw.get_exit_positions()
    assert len(positions) == 4
    assert all(isinstance(p, float) for p in positions)


def test_highway_repr():
    hw = Highway(length_km=50, num_exits=3, num_lanes=2, rng=_rng())
    r = repr(hw)
    assert "50" in r
    assert "3" in r


def test_reproducible_with_seed():
    hw1 = Highway(100, 8, 2, rng=random.Random(99))
    hw2 = Highway(100, 8, 2, rng=random.Random(99))
    assert hw1.get_exit_positions() == hw2.get_exit_positions()


def test_exit_repr():
    e = Exit(position_km=42.5, exit_id=3)
    r = repr(e)
    assert "42.5" in r
    assert "3" in r
