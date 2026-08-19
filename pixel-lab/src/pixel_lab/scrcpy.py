"""scrcpy integration — launch scrcpy against the connected device."""

from __future__ import annotations

import asyncio
import logging
import shutil

log = logging.getLogger(__name__)


async def is_scrcpy_available() -> bool:
    """Check if scrcpy is installed on the host."""
    return shutil.which("scrcpy") is not None


async def start_scrcpy(serial: str | None = None) -> tuple[bool, str]:
    """Launch scrcpy in a background process.

    Returns (success, message).
    """
    if not await is_scrcpy_available():
        return False, "scrcpy not found.\nInstall scrcpy and try again."

    cmd = ["scrcpy"]
    if serial:
        cmd += ["-s", serial]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        log.info("scrcpy started with PID %d", proc.pid)
        return True, "scrcpy launched."
    except FileNotFoundError:
        return False, "scrcpy not found.\nInstall scrcpy and try again."
    except Exception as exc:
        return False, f"Failed to launch scrcpy: {exc}"
