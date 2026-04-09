"""VPN connection management."""

import json
import logging
import time
from typing import Any

from .config import (
    CONNECTION_TIMEOUT_S,
    POLL_INTERVAL_S,
)
from .shell import run_cmd

log = logging.getLogger("gnosis_speedtest.vpn")

_NOT_CONNECTED = {"none", "connecting", "unknown"}


def get_raw_status() -> dict | None:
    """Get raw VPN status as a dictionary."""
    rc, stdout, stderr = run_cmd(["gnosis_vpn-ctl", "--json", "status"], timeout_s=15)
    if rc != 0:
        log.error("status failed (rc=%d): %s", rc, stderr.strip()[:200])
        return None
    try:
        return json.loads(stdout)
    except json.JSONDecodeError as exc:
        log.error("JSON parse error: %s", exc)
        return None


def get_destinations() -> list[dict]:
    """Get list of VPN destinations with id, location, and address."""
    status = get_raw_status()
    if not status:
        return []
    destinations = []
    for entry in status.get("Status", {}).get("destinations", []):
        dest = entry["destination"]
        addr_bytes: list[int] = dest["address"]
        addr_hex = "0x" + "".join(f"{b:02x}" for b in addr_bytes)
        destinations.append({
            "id": dest["id"],
            "location": dest.get("meta", {}).get("location", "Unknown"),
            "address": addr_hex,
        })
    return destinations


def _parse_state(raw: Any) -> str:
    """Parse connection state from raw status."""
    if isinstance(raw, dict):
        return next(iter(raw))
    return str(raw)


def get_connection_state(location_id: str) -> str:
    """Get the connection state for a specific location."""
    status = get_raw_status()
    if not status:
        return "Unknown"
    for entry in status.get("Status", {}).get("destinations", []):
        if entry["destination"]["id"] == location_id:
            return _parse_state(entry.get("connection_state", "None"))
    return "Unknown"


def wait_for_connection(
    location_id: str,
    timeout_s: int = CONNECTION_TIMEOUT_S
) -> float | None:
    """Wait for VPN to connect to a location.

    Args:
        location_id: The destination ID to connect to.
        timeout_s: Maximum time to wait in seconds.

    Returns:
        Connection time in seconds, or None if timed out.
    """
    log.info("Waiting for %s to connect (timeout %ds)…", location_id, timeout_s)
    t0 = time.monotonic()
    deadline = t0 + timeout_s
    prev: str | None = None
    while time.monotonic() < deadline:
        state = get_connection_state(location_id)
        elapsed = time.monotonic() - t0
        if state != prev:
            log.info("[%.1fs] %s: %r → %r", elapsed, location_id, prev, state)
            prev = state
        if state.lower() not in _NOT_CONNECTED:
            log.info("[%.1fs] %s connected", elapsed, location_id)
            return round(elapsed, 2)
        log.debug("[%.1fs] %s still %r…", elapsed, location_id, state)
        time.sleep(POLL_INTERVAL_S)
    log.error("Timed out waiting for %s after %ds", location_id, timeout_s)
    return None


def wait_for_disconnection(location_id: str, timeout_s: int = 60) -> bool:
    """Wait for VPN to disconnect from a location.

    Args:
        location_id: The destination ID that should disconnect.
        timeout_s: Maximum time to wait in seconds.

    Returns:
        True if disconnected, False if timed out.
    """
    log.info("Waiting for %s to disconnect…", location_id)
    deadline = time.monotonic() + timeout_s
    prev: str | None = None
    while time.monotonic() < deadline:
        state = get_connection_state(location_id)
        if state != prev:
            log.info("%s disconnect: %r → %r", location_id, prev, state)
            prev = state
        if state in ("None", "none"):
            log.info("%s disconnected", location_id)
            return True
        time.sleep(POLL_INTERVAL_S)
    log.warning("Timed out waiting for %s to disconnect", location_id)
    return False


def fix_dns() -> None:
    """Set DNS to Cloudflare's 1.1.1.1."""
    log.info("Fixing DNS → 1.1.1.1")
    rc, _, stderr = run_cmd(
        ["sudo", "tee", "/etc/resolv.conf"],
        timeout_s=10,
        stdin_data=b"nameserver 1.1.1.1\n"
    )
    if rc == 0:
        log.info("DNS fix applied.")
    else:
        log.warning("DNS fix failed: %s", stderr.strip()[:200])


def connect_to(destination: dict) -> bool:
    """Initiate connection to a VPN destination.

    Args:
        destination: Dict with 'id' key for the destination.

    Returns:
        True if connect command succeeded, False otherwise.
    """
    loc_id = destination["id"]
    log.info("Connecting to %s (%s)", loc_id, destination["location"])
    rc, stdout, stderr = run_cmd(["gnosis_vpn-ctl", "connect", loc_id], timeout_s=20)
    if rc != 0:
        log.error(
            "connect failed for %s (rc=%d): %s",
            loc_id,
            rc,
            stderr.strip()[:200]
        )
        return False
    log.debug("connect: %s", stdout.strip()[:200])
    return True


def disconnect_vpn() -> bool:
    """Disconnect from VPN.

    Returns:
        True if disconnected or already disconnected, False on error.
    """
    log.info("Disconnecting…")
    rc, _, stderr = run_cmd(["gnosis_vpn-ctl", "disconnect"], timeout_s=20)
    if rc != 0:
        if "not connected" in stderr.lower():
            log.debug("Already disconnected.")
            return True
        log.error("disconnect failed: %s", stderr.strip()[:200])
        return False
    return True


def vpn_connect(destination: dict) -> float | None:
    """Connect to destination and fix DNS.

    Args:
        destination: Dict with 'id' key for the destination.

    Returns:
        Connection time in seconds, or None on failure.
    """
    if not connect_to(destination):
        return None
    ct = wait_for_connection(destination["id"])
    if ct is None:
        disconnect_vpn()
        wait_for_disconnection(destination["id"], timeout_s=30)
        return None
    fix_dns()
    return ct


def vpn_disconnect(destination: dict) -> None:
    """Disconnect from VPN and wait for disconnection."""
    disconnect_vpn()
    wait_for_disconnection(destination["id"])
