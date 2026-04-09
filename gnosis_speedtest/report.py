"""Report generation and file output helpers."""

import json
from pathlib import Path
from typing import Any, Callable

from .config import LOG_DIR, _RUN_TS
from .stats import fmt_ms, fmt_mbit, col


def _write_json(path: Path, payload: dict) -> None:
    """Atomically write payload as JSON to path."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    tmp.rename(path)


def flush_live(live_file: Path | None, payload: dict) -> None:
    """Write the current results dict to the live JSON file (if configured)."""
    if live_file is None:
        return
    json_payload = {k: v for k, v in payload.items() if k != "_report"}
    _write_json(live_file, json_payload)


def save_results(payload: dict, mode: str) -> None:
    """Save report and JSON results to log directory."""
    report_file = LOG_DIR / f"report_{mode}_{_RUN_TS}.txt"
    results_file = LOG_DIR / f"results_{mode}_{_RUN_TS}.json"
    report = payload.get("_report", "")
    if report:
        print("\n" + report)
        report_file.write_text(report, encoding="utf-8")
    json_payload = {k: v for k, v in payload.items() if k != "_report"}
    _write_json(results_file, json_payload)


def render_locations_report(
    bl_samples: list[dict],
    vpn_samples: list[dict],
    bl_stats: dict,
    vpn_stats: list[dict],
    n_runs: int,
    warmup_s: int,
    wait_s: int
) -> str:
    """Render the full locations mode report."""
    from datetime import datetime, timezone

    now = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    L: list[str] = []

    L.append("=" * 90)
    L.append(f"  GNOSIS VPN SPEED TEST [locations]  —  {now}  ({n_runs} runs/location)")
    L.append(
        f"  Endpoint: Cloudflare anycast  |  DL: 10 MB  |  Baseline DL: +100 MB  |  UL: 10 MB"
    )
    L.append(f"  Warmup: {warmup_s}s  |  wait: {wait_s}s  |  log: {LOG_DIR}")
    L.append("=" * 90)

    # Baseline raw
    L.append("\nBASELINE (no VPN)")
    hdr = f"{'Run':>4}  {'PoP':>4}  {'Lat(ms)':>8}  {'DL 10MB':>9}  {'DL 100MB':>10}  {'UL':>8}  Status"
    L += ["─" * len(hdr), hdr, "─" * len(hdr)]
    for s in bl_samples:
        st = f"ERR:{s['error']}" if s["error"] else "ok"
        L.append(
            f"{s['run']:>4}  {col(s.get('cf_colo'), 4)}  {col(s['latency_ms'], 8, 1)}"
            f"  {col(s['download_mbits'], 9)}  {col(s.get('download_100mb_mbits'), 10)}"
            f"  {col(s['upload_mbits'], 8)}  {st}"
        )
    bs = bl_stats
    c = ",".join(bs["cf_colos_unique"]) or "N/A"
    L.append(
        f"\n  Summary ({bs['n_complete']}/{bs['n_total']}): PoP={c}  lat={fmt_ms(bs['latencies'])}ms"
        f"  dl10={fmt_mbit(bs['downloads'])}  dl100={fmt_mbit(bs['downloads_100mb'])}"
        f"  ul={fmt_mbit(bs['uploads'])} Mbit/s"
    )

    # VPN raw
    L.append("\n\nVPN EXIT TESTS (Mbit/s)")
    vhdr = (
        f"{'Location':<14} {'City':<14} {'Run':>4}  {'Conn':>6}  {'Lat':>6}  {'PoP':>4}"
        f"  {'DL 10MB':>9}  {'UL':>8}  Status"
    )
    L += ["─" * len(vhdr), vhdr, "─" * len(vhdr)]
    prev = None
    for s in vpn_samples:
        if prev and s["location_id"] != prev:
            L.append("")
        prev = s["location_id"]
        st = f"ERR:{s['error']}" if s["error"] else "ok"
        L.append(
            f"{s['location_id']:<14} {s['location']:<14} {s['run']:>4}"
            f"  {col(s['connect_time_s'], 6, 1)}  {col(s['latency_ms'], 6, 0)}"
            f"  {col(s.get('cf_colo'), 4)}  {col(s['download_mbits'], 9)}"
            f"  {col(s['upload_mbits'], 8)}  {st}"
        )

    # VPN summary
    L.append("\n\nVPN SUMMARY (mean ± stdev, complete runs)")
    shdr = (
        f"{'Location':<14} {'City':<14} {'ok':>3} {'PoP':>4}"
        f"  {'Conn(s)':>14}  {'Lat(ms)':>14}  {'DL 10MB':>16}  {'UL':>16}"
    )
    L += [shdr, "─" * len(shdr)]
    for st in vpn_stats:
        c = ",".join(st["cf_colos_unique"]) or "?"
        L.append(
            f"{st['location_id']:<14} {st['location']:<14} {st['n_complete']:>3} {c:>4}"
            f"  {fmt_ms(st['connect_times']):>14}  {fmt_ms(st['latencies']):>14}"
            f"  {fmt_mbit(st['downloads']):>16}  {fmt_mbit(st['uploads']):>16}"
        )
    L.append("\n" + "=" * 90)
    return "\n".join(L)


def render_per_location_report(
    title_lines: list[str],
    all_results: list[dict],
    columns: list[tuple[str, str, int]],
    row_fields: Callable[[dict], list[str]],
    include_summary: bool = False
) -> str:
    """Build a plain-text report for per-location download modes.

    Args:
        title_lines: Lines for the header section.
        all_results: List of result dicts, one per location.
        columns: List of (header, dict_key, width) for the per-download table.
        row_fields: Callable(download_dict) → list of formatted cell strings.
        include_summary: Whether to show mean ± stdev at end of each location.

    Returns:
        Formatted report string.
    """
    from datetime import datetime, timezone

    L: list[str] = []
    now = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    width = max(len(t) for t in title_lines) + 10
    L.append("=" * width)
    for t in title_lines:
        L.append(f"  {t}")
    L[-len(title_lines)] = f"  {title_lines[0]}  —  {now}"
    L.append("=" * width)

    for r in all_results:
        L.append(
            f"\n{r['location_id']} ({r['location']})  PoP={r.get('cf_colo', '?')}"
            f"  connect={r.get('connect_time_s', 'FAIL')}s"
            f"  lat={r.get('latency_ms', '?')}ms"
        )
        if r["error"]:
            L.append(f"  ERROR: {r['error']}")
            continue
        hdr = "  " + "  ".join(f"{name:>{w}}" for name, _, w in columns)
        L += [hdr, "  " + "─" * (len(hdr) - 2)]
        for d in r["downloads"]:
            L.append("  " + "  ".join(row_fields(d)))
        if include_summary and r.get("mean") is not None:
            n = len(
                [d for d in r["downloads"] if d["speed_mbits"] is not None]
            )
            L.append(
                f"\n  mean ± stdev: {r['mean']} ± {r['stdev']} Mbit/s  (n={n})"
            )

    L.append("\n" + "=" * width)
    return "\n".join(L)
