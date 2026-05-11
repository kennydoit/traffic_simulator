"""Highway model for the traffic simulator."""

import random
from typing import List


class Exit:
    """Represents a single highway exit ramp."""

    def __init__(self, position_km: float, exit_id: int) -> None:
        self.position_km = position_km
        self.exit_id = exit_id

    def __repr__(self) -> str:
        return f"Exit(id={self.exit_id}, pos={self.position_km:.1f} km)"


class Highway:
    """A randomly generated highway with a fixed length and a set of exits.

    Parameters
    ----------
    length_km:
        Total length of the highway in kilometres.
    num_exits:
        Number of exit ramps to place randomly along the highway.
    num_lanes:
        Number of lanes (in one direction).
    rng:
        Optional ``random.Random`` instance for reproducibility.  A new
        instance is created when *None* is supplied.
    """

    def __init__(
        self,
        length_km: float,
        num_exits: int,
        num_lanes: int,
        rng: random.Random = None,
    ) -> None:
        self.length_km = length_km
        self.num_lanes = num_lanes
        self._rng = rng if rng is not None else random.Random()
        self.exits: List[Exit] = self._generate_exits(num_exits)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _generate_exits(self, num_exits: int) -> List[Exit]:
        """Place *num_exits* exits at random km positions along the highway.

        Exits are kept at least 5 km from each end so that they can be
        seen clearly in the visualisation.
        """
        margin = 5.0
        positions = sorted(
            self._rng.uniform(margin, self.length_km - margin)
            for _ in range(num_exits)
        )
        return [Exit(pos, i + 1) for i, pos in enumerate(positions)]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_exit_positions(self) -> List[float]:
        """Return a list of exit positions in km (sorted ascending)."""
        return [e.position_km for e in self.exits]

    def __repr__(self) -> str:
        return (
            f"Highway(length={self.length_km} km, "
            f"lanes={self.num_lanes}, exits={len(self.exits)})"
        )
