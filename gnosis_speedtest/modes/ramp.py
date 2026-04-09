"""Ramp test mode: increasing download sizes per exit."""

import sys
from pathlib import Path

from ..config import (
    RAMP_SIZES,
    RAMP_GAP_S,
    RAMP_100MB_TIMEOUT_S,
)
from ..speedtest import run_cf_download, cf_download_url
from ..stats import col, size_label
from ..report import render_per_location_report, save_results
from ._shared import for_each_destination


def cmd_ramp(args) -> None:
    """Execute the ramp test mode."""
    live_file = Path(args.output) if args.output else None

    def run_test(dest: dict, ct, latency, colo):
        downloads = []
        for i, size in enumerate(RAMP_SIZES):
            print(f"Waiting {RAMP_GAP_S}s…")
            import time
            time.sleep(RAMP_GAP_S)
            label = size_label(size)
            url = cf_download_url(size)
            timeout = (
                RAMP_100MB_TIMEOUT_S if size >= 50 * 1024 * 1024 else 60
            )
            speed = run_cf_download(url, label, max_time_s=timeout)
            downloads.append({
                "size_bytes": size,
                "size_label": label,
                "speed_mbits": speed
            })
        return {"downloads": downloads}

    all_results = for_each_destination(
        "ramp",
        run_test,
        live_file=live_file
    )

    report = render_per_location_report(
        title_lines=[
            "RAMP DOWNLOAD TEST",
            f"Sizes: {', '.join(size_label(s) for s in RAMP_SIZES)}  |  {RAMP_GAP_S}s between each",
        ],
        all_results=all_results,
        columns=[
            ("Size", "size_label", 8),
            ("Speed (Mbit/s)", "speed_mbits", 15)
        ],
        row_fields=lambda d: [
            f"{d['size_label']:>8}",
            col(d["speed_mbits"], 15)
        ],
    )
    save_results({
        "_report": report,
        "mode": "ramp",
        "results": all_results
    }, "ramp")
