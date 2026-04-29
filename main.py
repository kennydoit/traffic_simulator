#!/usr/bin/env python3
"""Traffic Simulator – command-line entry point.

Usage
-----
Run with default configuration (config.json in current directory)::

    python main.py

Override the config file or output directory::

    python main.py --config my_config.json --output results/

Skip image generation (faster, reports only)::

    python main.py --no-images
"""

import argparse
import os
import sys

from traffic_simulator.config import load_config
from traffic_simulator.reporter import TrafficReporter
from traffic_simulator.simulation import TrafficSimulation
from traffic_simulator.visualizer import HighwayVisualizer


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Simulate highway traffic flow patterns.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "-c",
        "--config",
        default="config.json",
        metavar="FILE",
        help="Path to a JSON configuration file (default: config.json).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="DIR",
        help="Output directory – overrides the value in the config file.",
    )
    parser.add_argument(
        "--no-images",
        action="store_true",
        help="Skip generating highway PNG images (reports are still produced).",
    )
    args = parser.parse_args(argv)

    # ------------------------------------------------------------------ #
    # Configuration                                                         #
    # ------------------------------------------------------------------ #
    config = load_config(args.config)
    if args.output:
        config["simulation"]["output_dir"] = args.output

    output_dir = config["simulation"]["output_dir"]
    hw = config["highway"]
    veh = config["vehicles"]
    sim_cfg = config["simulation"]
    rush = config["rush_hour"]

    # ------------------------------------------------------------------ #
    # Summary                                                               #
    # ------------------------------------------------------------------ #
    _hr()
    print("  HIGHWAY TRAFFIC SIMULATOR")
    _hr()
    print(f"  Highway       : {hw['length_km']} km,  {hw['num_exits']} exits,  {hw['num_lanes']} lanes")
    print(f"  Initial stock : {veh['initial_cars']} cars,  {veh['initial_semis']} semi-trailers")
    print(f"  Duration      : {sim_cfg['duration_hours']} h  (step={sim_cfg['time_step_minutes']} min)")
    print(f"  Rush hours    : {rush['morning_start']}–{rush['morning_end']}  "
          f"and  {rush['evening_start']}–{rush['evening_end']}  "
          f"(×{rush['multiplier']})")
    print(f"  Output dir    : {output_dir}")
    _hr()

    # ------------------------------------------------------------------ #
    # Simulation                                                            #
    # ------------------------------------------------------------------ #
    print("Running simulation…", end="", flush=True)
    sim = TrafficSimulation(config)
    sim.run()
    print(f" done.  ({len(sim.report_records)} report intervals, "
          f"{len(sim.image_snapshots)} image snapshots)")

    # ------------------------------------------------------------------ #
    # Reports                                                               #
    # ------------------------------------------------------------------ #
    print("Generating reports…", end="", flush=True)
    reporter = TrafficReporter(config)
    reporter.generate_all(sim.report_records, output_dir)
    print(" done.")

    # ------------------------------------------------------------------ #
    # Images                                                                #
    # ------------------------------------------------------------------ #
    if not args.no_images:
        n = len(sim.image_snapshots)
        print(f"Rendering {n} highway images…", end="", flush=True)
        visualizer = HighwayVisualizer(sim.highway, config)
        image_dir = os.path.join(output_dir, "images")
        visualizer.render_all(sim.image_snapshots, image_dir)
        print(" done.")

    # ------------------------------------------------------------------ #
    # Final summary                                                         #
    # ------------------------------------------------------------------ #
    _hr()
    print("Output files:")
    print(f"  {os.path.join(output_dir, 'traffic_report.txt')}")
    print(f"  {os.path.join(output_dir, 'traffic_report.csv')}")
    print(f"  {os.path.join(output_dir, 'traffic_chart.png')}")
    if not args.no_images:
        print(f"  {os.path.join(output_dir, 'images', 'highway_NNNN_HHMM.png')}")
    _hr()
    return 0


def _hr() -> None:
    print("-" * 60)


if __name__ == "__main__":
    sys.exit(main())
