"""Shell command execution helpers."""

import logging
import subprocess
from typing import Any

log = logging.getLogger("gnosis_speedtest.shell")


def run_cmd(
    cmd: list[str],
    timeout_s: int = 30,
    stdin_data: bytes | None = None,
) -> tuple[int, str, str]:
    """Run a shell command and return (returncode, stdout, stderr).

    Args:
        cmd: Command and arguments as a list.
        timeout_s: Timeout in seconds. Default 30.
        stdin_data: Optional data to write to stdin.

    Returns:
        Tuple of (return_code, stdout_text, stderr_text).
        Return code -1 on timeout, -127 if command not found.
    """
    log.debug("CMD: %s", " ".join(cmd))
    try:
        result = subprocess.run(
            cmd,
            input=stdin_data,
            capture_output=True,
            timeout=timeout_s
        )
        stdout = result.stdout.decode("utf-8", errors="replace")
        stderr = result.stderr.decode("utf-8", errors="replace")
        if result.returncode not in (0, 28):
            log.warning(
                "CMD exited %d | stderr: %s",
                result.returncode,
                stderr.strip()[:300]
            )
        else:
            log.debug("CMD rc=%d stdout_len=%d", result.returncode, len(stdout))
        return result.returncode, stdout, stderr
    except subprocess.TimeoutExpired as exc:
        log.error("CMD timed out after %ds: %s", timeout_s, " ".join(cmd))
        return -1, "", "process_timeout"
    except FileNotFoundError as exc:
        log.error("CMD not found: %s", cmd[0])
        return -127, "", "not_found"
    except Exception as exc:
        log.error("CMD exception: %s", exc)
        return -1, "", str(exc)
