"""Report generation for the traffic simulator."""

import csv
import os
from typing import List

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from .simulation import SimulationState


class TrafficReporter:
    """Generate summary reports from collected simulation snapshots.

    Three artefacts are produced:

    * ``traffic_report.csv``  – tabular data for every report interval
    * ``traffic_report.txt``  – human-readable text summary
    * ``traffic_chart.png``   – line/area chart of vehicle counts over time
    """

    def __init__(self, config: dict) -> None:
        self._config = config

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_all(
        self, records: List[SimulationState], output_dir: str
    ) -> None:
        """Write all report artefacts to *output_dir*."""
        os.makedirs(output_dir, exist_ok=True)
        self.generate_csv(records, os.path.join(output_dir, "traffic_report.csv"))
        self.generate_text_report(
            records, os.path.join(output_dir, "traffic_report.txt")
        )
        self.generate_chart(records, os.path.join(output_dir, "traffic_chart.png"))

    def generate_csv(
        self, records: List[SimulationState], output_path: str
    ) -> None:
        """Write a CSV file with one row per snapshot."""
        _ensure_dir(output_path)
        with open(output_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["Time", "Cars", "Semi-Trailers", "Total"])
            for r in records:
                writer.writerow(
                    [r.sim_time.strftime("%H:%M"), r.num_cars, r.num_semis, r.total]
                )

    def generate_text_report(
        self, records: List[SimulationState], output_path: str
    ) -> None:
        """Write a formatted plain-text report."""
        _ensure_dir(output_path)
        hw = self._config["highway"]
        rush = self._config["rush_hour"]
        sim = self._config["simulation"]

        with open(output_path, "w", encoding="utf-8") as fh:
            sep = "=" * 64
            dash = "-" * 64
            fh.write(f"{sep}\n")
            fh.write("HIGHWAY TRAFFIC SIMULATION REPORT\n")
            fh.write(f"{sep}\n\n")

            fh.write("Highway Configuration\n")
            fh.write(f"{dash}\n")
            fh.write(f"  Length        : {hw['length_km']} km\n")
            fh.write(f"  Exits         : {hw['num_exits']}\n")
            fh.write(f"  Lanes         : {hw['num_lanes']}\n\n")

            fh.write("Rush-Hour Windows\n")
            fh.write(f"{dash}\n")
            fh.write(
                f"  Morning       : {rush['morning_start']} – {rush['morning_end']}\n"
            )
            fh.write(
                f"  Evening       : {rush['evening_start']} – {rush['evening_end']}\n"
            )
            fh.write(f"  Multiplier    : {rush['multiplier']}×\n\n")

            fh.write("Traffic Counts  (15-minute intervals)\n")
            fh.write(f"{dash}\n")
            fh.write(f"{'Time':<8}  {'Cars':>6}  {'Semis':>6}  {'Total':>6}\n")
            fh.write(f"{dash}\n")
            for r in records:
                fh.write(
                    f"{r.sim_time.strftime('%H:%M'):<8}  "
                    f"{r.num_cars:>6}  {r.num_semis:>6}  {r.total:>6}\n"
                )
            fh.write(f"{dash}\n\n")

            if records:
                peak = max(records, key=lambda r: r.total)
                avg = sum(r.total for r in records) / len(records)
                fh.write(
                    f"Peak traffic    : {peak.total} vehicles "
                    f"at {peak.sim_time.strftime('%H:%M')}\n"
                )
                fh.write(f"Average on road : {avg:.1f} vehicles\n")

    def generate_chart(
        self, records: List[SimulationState], output_path: str
    ) -> None:
        """Save a line/area chart of vehicle counts over time."""
        if not records:
            return

        _ensure_dir(output_path)

        times = list(range(len(records)))
        cars = [r.num_cars for r in records]
        semis = [r.num_semis for r in records]
        totals = [r.total for r in records]

        fig, ax = plt.subplots(figsize=(16, 5))

        # Shade rush-hour periods first (behind everything)
        rush = self._config["rush_hour"]
        self._shade_rush_hours(ax, records, rush)

        ax.fill_between(times, cars, alpha=0.35, color="#2979FF", label="Cars")
        ax.fill_between(times, semis, alpha=0.35, color="#FF5722", label="Semi-Trailers")
        ax.plot(times, totals, color="#6A1B9A", linewidth=2, label="Total", zorder=3)

        # x-axis: show a label every full hour
        hour_ticks = [
            i
            for i, r in enumerate(records)
            if r.sim_time.minute == 0
        ]
        hour_labels = [records[i].sim_time.strftime("%H:%M") for i in hour_ticks]
        ax.set_xticks(hour_ticks)
        ax.set_xticklabels(hour_labels, rotation=45, ha="right", fontsize=9)

        ax.set_xlabel("Time of Day", fontsize=11)
        ax.set_ylabel("Vehicles on Highway", fontsize=11)
        ax.set_title(
            "Highway Traffic Volume Over 24 Hours", fontsize=13, fontweight="bold"
        )
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3)
        ax.set_xlim(0, len(records) - 1)
        ax.set_ylim(bottom=0)

        plt.tight_layout()
        plt.savefig(output_path, dpi=100, bbox_inches="tight")
        plt.close(fig)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _shade_rush_hours(self, ax, records, rush_cfg: dict) -> None:
        """Shade the rush-hour intervals in the chart background."""

        def _p(s: str) -> int:
            hh, mm = s.split(":")
            return int(hh) * 60 + int(mm)

        ms = _p(rush_cfg.get("morning_start", "07:00"))
        me = _p(rush_cfg.get("morning_end", "10:00"))
        es = _p(rush_cfg.get("evening_start", "15:00"))
        ee = _p(rush_cfg.get("evening_end", "19:00"))

        start_idx = end_idx = None
        for i, r in enumerate(records):
            t = r.sim_time.hour * 60 + r.sim_time.minute
            in_rush = (ms <= t < me) or (es <= t < ee)
            if in_rush and start_idx is None:
                start_idx = i
            elif not in_rush and start_idx is not None:
                end_idx = i
                ax.axvspan(
                    start_idx, end_idx, alpha=0.12, color="orange", label="_rush"
                )
                start_idx = end_idx = None

        if start_idx is not None:
            ax.axvspan(
                start_idx,
                len(records) - 1,
                alpha=0.12,
                color="orange",
                label="_rush",
            )
        # Add a single legend entry for rush hours
        rush_patch = plt.Rectangle((0, 0), 1, 1, fc="orange", alpha=0.35)
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(
            handles + [rush_patch],
            [l for l in labels if not l.startswith("_")] + ["Rush Hour"],
            fontsize=10,
        )


# ---------------------------------------------------------------------------
# Module-level helpers
# ---------------------------------------------------------------------------


def _ensure_dir(path: str) -> None:
    """Create parent directories for *path* if they do not exist."""
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
