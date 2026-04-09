"""CLI entry point for Gnosis VPN Speed Tester."""

import argparse
import logging
import sys
from datetime import datetime

from .config import (
    DEFAULT_RUNS,
    DEFAULT_WARMUP_S,
    DEFAULT_WAIT_BETWEEN_S,
    LOG_DIR,
)
from .modes.locations import cmd_locations
from .modes.repeated import cmd_repeated
from .modes.ramp import cmd_ramp
from .modes.gap import cmd_gap
import gnosis_speedtest.config as config_module


def main() -> None:
    """Main entry point."""
    # Set up run timestamp and log file
    _run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    config_module._RUN_TS = _run_ts
    
    # Configure logging
    log_file = LOG_DIR / f"speedtest_{_run_ts}.log"
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s.%(msecs)03d [%(levelname)-8s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )

    parser = argparse.ArgumentParser(
        description="Gnosis VPN speed tester — multiple test modes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\nmodes:
  locations   Baseline + per-exit upload/download/latency (N runs each)
  repeated    6 × 10 MB download per exit (immediately, then 60 s gaps)
  ramp        Download 50 KB → 500 KB → 5 MB → 50 MB (60 s gaps)
  gap         13 × 10 MB download with increasing pauses (0 → 55 s)
""",
    )
    parser.add_argument(
        "-o", "--output",
        metavar="FILE",
        help="Write live JSON results to FILE (updated after every test)"
    )
    sub = parser.add_subparsers(dest="mode")

    # -- locations --
    p_loc = sub.add_parser(
        "locations",
        help="Full location benchmark (baseline + VPN exits)"
    )
    p_loc.add_argument("--runs", type=int, default=DEFAULT_RUNS)
    p_loc.add_argument("--warmup", type=int, default=DEFAULT_WARMUP_S)
    p_loc.add_argument("--wait", type=int, default=DEFAULT_WAIT_BETWEEN_S)
    p_loc.set_defaults(func=cmd_locations)

    # -- repeated --
    p_rep = sub.add_parser(
        "repeated",
        help="6 × 10 MB download (immediate + 60 s gaps)"
    )
    p_rep.set_defaults(func=cmd_repeated)

    # -- ramp --
    p_ramp = sub.add_parser(
        "ramp",
        help="Download 50KB→500KB→5MB→50MB (60 s gaps)"
    )
    p_ramp.set_defaults(func=cmd_ramp)

    # -- gap --
    p_gap = sub.add_parser(
        "gap",
        help="13 × 10 MB with increasing pauses (0→55 s)"
    )
    p_gap.set_defaults(func=cmd_gap)

    args = parser.parse_args()
    if args.mode is None:
        parser.print_help()
        sys.exit(0)

    print(f"Gnosis VPN Speed Tester — mode: {args.mode} — log: {log_file}")
    args.func(args)
    print("Done.")


if __name__ == "__main__":
    main()
