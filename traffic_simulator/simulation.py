"""Core simulation engine for the traffic simulator."""

import random
from datetime import datetime, timedelta
from typing import List, Tuple

from .highway import Highway
from .vehicle import Vehicle, VehicleType


class SimulationState:
    """A snapshot of the highway at a single point in simulation time."""

    def __init__(self, sim_time: datetime, vehicles: List[Vehicle]) -> None:
        self.sim_time = sim_time
        self.vehicles: List[Vehicle] = list(vehicles)
        self.num_cars: int = sum(
            1 for v in vehicles if v.vehicle_type == VehicleType.CAR
        )
        self.num_semis: int = sum(
            1 for v in vehicles if v.vehicle_type == VehicleType.SEMI
        )
        self.total: int = len(vehicles)

    def __repr__(self) -> str:
        return (
            f"SimulationState(time={self.sim_time.strftime('%H:%M')}, "
            f"cars={self.num_cars}, semis={self.num_semis})"
        )


class TrafficSimulation:
    """Time-stepped highway traffic simulation.

    Vehicles enter the highway at km 0 and travel toward km *length*.
    They leave either when they pass the end of the highway or when they
    randomly take an exit ramp.  Between 07:00–10:00 and 15:00–19:00
    (configurable) the vehicle spawn rate is multiplied by a rush-hour
    factor (also configurable).

    Parameters
    ----------
    config:
        A configuration dictionary as returned by :func:`load_config`.
    """

    def __init__(self, config: dict) -> None:
        self._config = config
        self._hw_cfg = config["highway"]
        self._veh_cfg = config["vehicles"]
        self._rush_cfg = config["rush_hour"]
        self._sim_cfg = config["simulation"]

        # Reproducible randomness
        seed = self._sim_cfg.get("random_seed")
        self._rng = random.Random(seed)

        # Build the highway with its own RNG stream
        self.highway = Highway(
            length_km=self._hw_cfg["length_km"],
            num_exits=self._hw_cfg["num_exits"],
            num_lanes=self._hw_cfg["num_lanes"],
            rng=random.Random(self._rng.randint(0, 2**32 - 1)),
        )

        # Simulation clock
        h, m = _parse_hhmm(self._sim_cfg.get("start_time", "00:00"))
        self.current_time = datetime(2024, 1, 1, h, m)

        self._dt_minutes: float = self._sim_cfg["time_step_minutes"]
        self._dt_hours: float = self._dt_minutes / 60.0

        # Active vehicles on the highway
        self.vehicles: List[Vehicle] = []
        self._initialise_vehicles()

        # Collected snapshots
        self.report_records: List[SimulationState] = []
        self.image_snapshots: List[SimulationState] = []

        report_interval = self._sim_cfg["report_interval_minutes"]
        image_interval = self._sim_cfg["image_interval_minutes"]
        self._next_report_time = self.current_time
        self._next_image_time = self.current_time
        self._report_delta = timedelta(minutes=report_interval)
        self._image_delta = timedelta(minutes=image_interval)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def step(self) -> None:
        """Advance the simulation by one time step."""
        # Record snapshots *before* advancing so the first snapshot is at t=0
        if self.current_time >= self._next_report_time:
            self.report_records.append(self._snapshot())
            self._next_report_time += self._report_delta

        if self.current_time >= self._next_image_time:
            self.image_snapshots.append(self._snapshot())
            self._next_image_time += self._image_delta

        self._spawn_vehicles()
        self._advance_vehicles()
        self.current_time += timedelta(minutes=self._dt_minutes)

    def run(self) -> None:
        """Run the full simulation for the configured duration."""
        duration_hours = self._sim_cfg["duration_hours"]
        total_steps = int(duration_hours * 60 / self._dt_minutes)

        for _ in range(total_steps):
            self.step()

        # Capture a final snapshot at the very end
        self.report_records.append(self._snapshot())
        self.image_snapshots.append(self._snapshot())

    # ------------------------------------------------------------------
    # Rush-hour helpers (exposed for testing)
    # ------------------------------------------------------------------

    def is_rush_hour(self) -> bool:
        """Return ``True`` if the current simulation time is rush hour."""
        t = self.current_time.hour * 60 + self.current_time.minute

        ms = _parse_hhmm(self._rush_cfg["morning_start"])
        me = _parse_hhmm(self._rush_cfg["morning_end"])
        es = _parse_hhmm(self._rush_cfg["evening_start"])
        ee = _parse_hhmm(self._rush_cfg["evening_end"])

        morning_start = ms[0] * 60 + ms[1]
        morning_end = me[0] * 60 + me[1]
        evening_start = es[0] * 60 + es[1]
        evening_end = ee[0] * 60 + ee[1]

        return (morning_start <= t < morning_end) or (
            evening_start <= t < evening_end
        )

    def get_spawn_rates(self) -> Tuple[float, float]:
        """Return (cars_per_minute, semis_per_minute) for the current time."""
        base_cars = self._rush_cfg["base_cars_per_minute"]
        base_semis = self._rush_cfg["base_semis_per_minute"]
        if self.is_rush_hour():
            mult = self._rush_cfg["multiplier"]
            return base_cars * mult, base_semis * mult
        return base_cars, base_semis

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _snapshot(self) -> SimulationState:
        return SimulationState(self.current_time, self.vehicles)

    def _make_vehicle(
        self, vehicle_type: VehicleType, position_km: float
    ) -> Vehicle:
        """Create a vehicle of *vehicle_type* at *position_km*."""
        if vehicle_type == VehicleType.CAR:
            speed_range = self._veh_cfg["car_speed_kmh"]
        else:
            speed_range = self._veh_cfg["semi_speed_kmh"]

        speed = self._rng.uniform(speed_range["min"], speed_range["max"])
        lane = self._rng.randint(0, self.highway.num_lanes - 1)
        return Vehicle(vehicle_type, lane, position_km, speed)

    def _initialise_vehicles(self) -> None:
        """Scatter the initial vehicle population across the highway."""
        for _ in range(self._veh_cfg["initial_cars"]):
            pos = self._rng.uniform(0, self.highway.length_km)
            self.vehicles.append(self._make_vehicle(VehicleType.CAR, pos))

        for _ in range(self._veh_cfg["initial_semis"]):
            pos = self._rng.uniform(0, self.highway.length_km)
            self.vehicles.append(self._make_vehicle(VehicleType.SEMI, pos))

    def _spawn_vehicles(self) -> None:
        """Add new vehicles entering at the highway start (km 0)."""
        cars_per_min, semis_per_min = self.get_spawn_rates()

        n_cars = int(cars_per_min * self._dt_minutes)
        if self._rng.random() < (cars_per_min * self._dt_minutes) % 1.0:
            n_cars += 1

        n_semis = int(semis_per_min * self._dt_minutes)
        if self._rng.random() < (semis_per_min * self._dt_minutes) % 1.0:
            n_semis += 1

        for _ in range(n_cars):
            self.vehicles.append(self._make_vehicle(VehicleType.CAR, 0.0))
        for _ in range(n_semis):
            self.vehicles.append(self._make_vehicle(VehicleType.SEMI, 0.0))

    def _advance_vehicles(self) -> None:
        """Move all vehicles and remove those that have left the highway."""
        exit_positions = self.highway.get_exit_positions()
        remaining: List[Vehicle] = []

        for vehicle in self.vehicles:
            prev_pos = vehicle.position_km
            vehicle.advance(self._dt_hours)

            # Check whether the vehicle takes one of the exits it passes
            took_exit = False
            for exit_pos in exit_positions:
                if prev_pos < exit_pos <= vehicle.position_km:
                    # 5 % chance per exit the vehicle leaves the highway
                    if self._rng.random() < 0.05:
                        took_exit = True
                        break

            if not took_exit and vehicle.position_km < self.highway.length_km:
                remaining.append(vehicle)

        self.vehicles = remaining


# ---------------------------------------------------------------------------
# Module-level helpers
# ---------------------------------------------------------------------------


def _parse_hhmm(time_str: str) -> Tuple[int, int]:
    """Parse a ``"HH:MM"`` string into ``(hour, minute)``."""
    h, m = time_str.split(":")
    return int(h), int(m)
