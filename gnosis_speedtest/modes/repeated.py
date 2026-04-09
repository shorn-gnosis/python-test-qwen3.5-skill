"""Repeated test mode: 6 × 10 MB downloads per exit."""

import sys
from pathlib import Path

from ..config import (
    REPEATED_COUNT,
    REPEATED_GAP_S,
    CF_DL_10MB,
)
from ..speedtest import run_cf_download
from ..stats import mean, stdev, col
from ..report import render_per_location_report, save_results
from ._shared import for_each_destination


def cmd_repeated(args) -> None:
    """Execute the repeated test mode."""
    live_file = Path(args.output) if args.output else None

    def run_test(dest: dict, ct, latency, colo):
        downloads = []
        for i in range(1, REPEATED_COUNT + 1):
            if i > 1:
                print(f"Waiting {REPEATED_GAP_S}s before download {i}…")
                import time
                time.sleep(REPEATED_GAP_S)
            else:
                print(f"Download {i}: immediately after connect")
            speed = run_cf_download(CF_DL_10MB, f"10MB-#{i}")
            downloads.append({
                "run": i,
                "gap_before_s": 0 if i == 1 else REPEATED_GAP_S,
                "speed_mbits": speed
            })
        speeds = [
            d["speed_mbits"] for d in downloads
            if d["speed_mbits"] is not None
        ]
        return {
            "downloads": downloads,
            "mean": round(mean(speeds), 2) if speeds else None,
            "stdev": round(stdev(speeds), 2) if speeds else None,
        }

    all_results = for_each_destination(
        "repeated",
        run_test,
        live_file=live_file
    )

    report = render_per_location_report(
        title_lines=[
            "REPEATED DOWNLOAD TEST",
            f"{REPEATED_COUNT} × 10 MB  |  first: immediately after connect  |  then: {REPEATED_GAP_S}s gaps",
        ],
        all_results=all_results,
        columns=[
            ("#", "run", 3),
            ("Gap(s)", "gap_before_s", 7),
            ("Speed (Mbit/s)", "speed_mbits", 15)
        ],
        row_fields=lambda d: [
            f"{d['run']:>3}",
            f"{d['gap_before_s']:>7}",
            col(d["speed_mbits"], 15)
        ],
        include_summary=True,
    )
    save_results({
        "_report": report,
        "mode": "repeated",
        "results": all_results
    }, "repeated")
