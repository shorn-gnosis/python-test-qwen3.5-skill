"""Gap test mode: 13 × 10 MB downloads with increasing pauses."""

import sys
from pathlib import Path

from ..config import (
    GAP_WARMUP_S,
    GAP_SCHEDULE,
    CF_DL_10MB,
)
from ..speedtest import run_cf_download
from ..stats import mean, stdev, col
from ..report import render_per_location_report, save_results
from ._shared import for_each_destination


def cmd_gap(args) -> None:
    """Execute the gap test mode."""
    live_file = Path(args.output) if args.output else None

    def run_test(dest: dict, ct, latency, colo):
        print(f"Warmup: waiting {GAP_WARMUP_S}s…")
        import time
        time.sleep(GAP_WARMUP_S)
        downloads = []
        for i, gap in enumerate(GAP_SCHEDULE, 1):
            if gap > 0:
                print(f"Waiting {gap}s before download {i}…")
                time.sleep(gap)
            else:
                print(f"Download {i}: no gap")
            speed = run_cf_download(CF_DL_10MB, f"10MB-gap{gap}s-#{i}")
            downloads.append({
                "run": i,
                "gap_before_s": gap,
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
        "gap",
        run_test,
        live_file=live_file
    )

    report = render_per_location_report(
        title_lines=[
            "INCREASING GAP DOWNLOAD TEST",
            f"{len(GAP_SCHEDULE)} × 10 MB  |  warmup: {GAP_WARMUP_S}s  |  gaps: {GAP_SCHEDULE}",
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
        "mode": "gap",
        "results": all_results
    }, "gap")
