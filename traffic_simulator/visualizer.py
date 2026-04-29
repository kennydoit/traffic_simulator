"""Highway visualizer – produces PNG snapshots of the simulation state."""

import os
from typing import List

import matplotlib

matplotlib.use("Agg")  # non-interactive backend; must be set before pyplot import

import matplotlib.patches as patches
import matplotlib.pyplot as plt

from .highway import Highway
from .simulation import SimulationState
from .vehicle import VehicleType


# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
_GRASS = "#4CAF50"
_ROAD = "#4A4A4A"
_SHOULDER = "#F5C518"   # yellow shoulder line
_LANE_MARK = "#FFFFFF"
_EXIT_COLOUR = "#FFD700"
_CAR_COLOUR = "#2979FF"
_SEMI_COLOUR = "#FF5722"


class HighwayVisualizer:
    """Render simulation snapshots to PNG images.

    The highway is drawn top-down as a horizontal strip.  Each vehicle is
    shown as a small coloured rectangle whose x-position reflects its km
    position on the highway.  Vehicle sizes are scaled up so they remain
    visible at highway scale (this is a schematic, not a to-scale drawing).

    Parameters
    ----------
    highway:
        The :class:`Highway` instance used in the simulation.
    config:
        The full configuration dictionary.
    """

    # Visual vehicle heights relative to one lane unit
    _VEH_HEIGHT_FRAC = 0.70
    # Minimum visual widths in km so vehicles are always visible
    _MIN_CAR_KM = 0.40
    _MIN_SEMI_KM = 0.80

    def __init__(self, highway: Highway, config: dict) -> None:
        self.highway = highway
        self._rush_cfg = config.get("rush_hour", {})

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render(self, state: SimulationState, output_path: str) -> None:
        """Render *state* and save it to *output_path* (PNG)."""
        num_lanes = self.highway.num_lanes
        lane_h = 1.0          # height of one lane in data-units
        margin_y = 1.0        # vertical margin above/below road
        road_bottom = margin_y
        road_top = road_bottom + num_lanes * lane_h
        plot_h = road_top + margin_y

        fig, ax = plt.subplots(figsize=(20, 4))
        ax.set_xlim(0, self.highway.length_km)
        ax.set_ylim(0, plot_h)
        ax.set_facecolor(_GRASS)
        ax.set_yticks([])

        # ---- Road surface ------------------------------------------------
        road_rect = patches.Rectangle(
            (0, road_bottom),
            self.highway.length_km,
            num_lanes * lane_h,
            linewidth=0,
            facecolor=_ROAD,
        )
        ax.add_patch(road_rect)

        # Shoulder lines
        for y in (road_bottom, road_top):
            ax.plot(
                [0, self.highway.length_km],
                [y, y],
                color=_SHOULDER,
                linewidth=2.5,
            )

        # Lane dividers (dashed white)
        for lane_i in range(1, num_lanes):
            y = road_bottom + lane_i * lane_h
            ax.plot(
                [0, self.highway.length_km],
                [y, y],
                color=_LANE_MARK,
                linewidth=1,
                linestyle="--",
                dashes=(6, 4),
            )

        # ---- Exits -------------------------------------------------------
        for exit_obj in self.highway.exits:
            x = exit_obj.position_km
            ax.plot(
                [x, x],
                [road_bottom, road_top],
                color=_EXIT_COLOUR,
                linewidth=2.5,
                alpha=0.9,
                zorder=3,
            )
            ax.text(
                x,
                road_top + 0.15,
                f"E{exit_obj.exit_id}",
                ha="center",
                va="bottom",
                fontsize=6,
                color=_EXIT_COLOUR,
                fontweight="bold",
            )

        # ---- Vehicles ----------------------------------------------------
        for vehicle in state.vehicles:
            if vehicle.vehicle_type == VehicleType.CAR:
                veh_w = self._MIN_CAR_KM
                colour = _CAR_COLOUR
            else:
                veh_w = self._MIN_SEMI_KM
                colour = _SEMI_COLOUR

            veh_h = lane_h * self._VEH_HEIGHT_FRAC
            veh_y = road_bottom + vehicle.lane * lane_h + (lane_h - veh_h) / 2
            veh_x = max(0.0, vehicle.position_km - veh_w / 2)

            rect = patches.FancyBboxPatch(
                (veh_x, veh_y),
                veh_w,
                veh_h,
                boxstyle="round,pad=0.02",
                linewidth=0.4,
                edgecolor="black",
                facecolor=colour,
                alpha=0.85,
                zorder=4,
            )
            ax.add_patch(rect)

        # ---- Title and legend -------------------------------------------
        time_str = state.sim_time.strftime("%H:%M")
        rush_tag = "  ⚡ RUSH HOUR" if self._is_rush_hour(state.sim_time) else ""
        ax.set_title(
            f"Highway Traffic Simulation  —  {time_str}{rush_tag}\n"
            f"Cars: {state.num_cars}  |  Semi-Trailers: {state.num_semis}"
            f"  |  Total: {state.total}",
            fontsize=12,
            fontweight="bold",
            pad=6,
        )
        ax.set_xlabel("Highway Position (km)", fontsize=10)

        car_patch = patches.Patch(facecolor=_CAR_COLOUR, label=f"Cars ({state.num_cars})")
        semi_patch = patches.Patch(facecolor=_SEMI_COLOUR, label=f"Semi-Trailers ({state.num_semis})")
        exit_line = plt.Line2D(
            [0], [0], color=_EXIT_COLOUR, linewidth=2.5, label="Exit ramp"
        )
        ax.legend(
            handles=[car_patch, semi_patch, exit_line],
            loc="upper right",
            fontsize=9,
            framealpha=0.85,
        )

        plt.tight_layout()
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        plt.savefig(output_path, dpi=100, bbox_inches="tight")
        plt.close(fig)

    def render_all(self, snapshots: List[SimulationState], output_dir: str) -> int:
        """Render every snapshot in *snapshots* to ``output_dir``.

        Files are named ``highway_NNNN_HHMM.png``.

        Returns
        -------
        int
            Number of images written.
        """
        os.makedirs(output_dir, exist_ok=True)
        for i, state in enumerate(snapshots):
            time_tag = state.sim_time.strftime("%H%M")
            path = os.path.join(output_dir, f"highway_{i:04d}_{time_tag}.png")
            self.render(state, path)
        return len(snapshots)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _is_rush_hour(self, sim_time) -> bool:
        h, m = sim_time.hour, sim_time.minute
        t = h * 60 + m

        def _p(s: str) -> int:
            hh, mm = s.split(":")
            return int(hh) * 60 + int(mm)

        ms = _p(self._rush_cfg.get("morning_start", "07:00"))
        me = _p(self._rush_cfg.get("morning_end", "10:00"))
        es = _p(self._rush_cfg.get("evening_start", "15:00"))
        ee = _p(self._rush_cfg.get("evening_end", "19:00"))
        return (ms <= t < me) or (es <= t < ee)
