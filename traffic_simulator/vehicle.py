"""Vehicle classes for the traffic simulator."""

from enum import Enum


class VehicleType(Enum):
    """Supported vehicle types."""

    CAR = "car"
    SEMI = "semi"


class Vehicle:
    """Represents a vehicle traveling on the highway.

    Positions are measured in kilometres from the highway start.
    Speeds are in km/h.  Lengths are in metres.
    """

    # Physical lengths in metres
    _LENGTHS = {
        VehicleType.CAR: 4.5,
        VehicleType.SEMI: 18.0,
    }

    def __init__(
        self,
        vehicle_type: VehicleType,
        lane: int,
        position_km: float,
        speed_kmh: float,
    ) -> None:
        self.vehicle_type = vehicle_type
        self.lane = lane
        self.position_km = position_km
        self.speed_kmh = speed_kmh

    @property
    def length_m(self) -> float:
        """Physical length of the vehicle in metres."""
        return self._LENGTHS[self.vehicle_type]

    def advance(self, dt_hours: float) -> None:
        """Move the vehicle forward by *dt_hours* hours."""
        self.position_km += self.speed_kmh * dt_hours

    def __repr__(self) -> str:
        return (
            f"Vehicle({self.vehicle_type.value}, lane={self.lane}, "
            f"pos={self.position_km:.2f}km, speed={self.speed_kmh:.1f}km/h)"
        )
