"""Shared utilities for test modes."""

import sys
import time
from pathlib import Path
from typing import Any, Callable

from ..config import PAUSE_BETWEEN_LOCS_S
from ..vpn import get_destinations, vpn_connect, vpn_disconnect
from ..speedtest import probe_latency_and_colo
from ..report import flush_live


def for_each_destination(
    mode_name: str,
    run_test: Callable[[dict, float | None, float | None, str | None], dict],
    live_file: Path | None = None
) -> list[dict]:
    """Iterate all VPN destinations: connect, probe, call run_test(), disconnect.

    Args:
        mode_name: Name of the mode for logging.
        run_test: Callback that performs mode-specific work. Receives
            (dest, connect_time, latency_ms, colo) and returns a dict
            of extra fields to merge into the per-location result.
        live_file: Optional path for live JSON updates.

    Returns:
        List of result dicts, one per location.
    """
    destinations = get_destinations()
    if not destinations:
        sys.exit(1)
    vpn_disconnect({"id": "__dummy__"})
    time.sleep(2)

    all_results: list[dict] = []

    for di, dest in enumerate(destinations, 1):
        loc_id = dest["id"]
        print(f"\n=== [{mode_name}] Location {di}/{len(destinations)}: {loc_id} ===")

        ct = vpn_connect(dest)
        if ct is None:
            all_results.append({
                "location_id": loc_id,
                "location": dest["location"],
                "connect_time_s": None,
                "error": "connect_failed",
                "cf_colo": None,
                "downloads": []
            })
            flush_live(live_file, {"mode": mode_name, "results": all_results})
            continue

        latency, colo = probe_latency_and_colo()
        extra = run_test(dest, ct, latency, colo)
        vpn_disconnect(dest)

        result = {
            "location_id": loc_id,
            "location": dest["location"],
            "connect_time_s": ct,
            "cf_colo": colo,
            "latency_ms": latency,
            "error": None,
        }
        result.update(extra)
        all_results.append(result)
        flush_live(live_file, {"mode": mode_name, "results": all_results})

        if di < len(destinations):
            time.sleep(PAUSE_BETWEEN_LOCS_S)

    return all_results
