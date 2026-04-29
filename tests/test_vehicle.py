"""Tests for the Vehicle class."""

import pytest

from traffic_simulator.vehicle import Vehicle, VehicleType


def test_car_length():
    car = Vehicle(VehicleType.CAR, lane=0, position_km=0.0, speed_kmh=100.0)
    assert car.length_m == 4.5


def test_semi_length():
    semi = Vehicle(VehicleType.SEMI, lane=0, position_km=0.0, speed_kmh=80.0)
    assert semi.length_m == 18.0


def test_advance_one_hour():
    car = Vehicle(VehicleType.CAR, lane=0, position_km=0.0, speed_kmh=60.0)
    car.advance(1.0)
    assert car.position_km == pytest.approx(60.0)


def test_advance_fractional_hour():
    car = Vehicle(VehicleType.CAR, lane=0, position_km=10.0, speed_kmh=120.0)
    car.advance(0.5)  # 30 minutes
    assert car.position_km == pytest.approx(70.0)


def test_advance_zero():
    car = Vehicle(VehicleType.CAR, lane=1, position_km=50.0, speed_kmh=100.0)
    car.advance(0.0)
    assert car.position_km == pytest.approx(50.0)


def test_repr_contains_type_and_position():
    car = Vehicle(VehicleType.CAR, lane=1, position_km=50.0, speed_kmh=100.0)
    r = repr(car)
    assert "car" in r
    assert "50.00km" in r


def test_vehicle_type_enum_values():
    assert VehicleType.CAR.value == "car"
    assert VehicleType.SEMI.value == "semi"
