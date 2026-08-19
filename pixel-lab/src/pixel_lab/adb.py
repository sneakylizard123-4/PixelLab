"""ADB wrapper — subprocess execution, device detection, disconnect handling."""

from __future__ import annotations

import asyncio
import logging
from enum import Enum
from typing import Optional

log = logging.getLogger(__name__)


class DeviceStatus(Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNAUTHORIZED = "unauthorized"
    NO_DEVICE = "no_device"


def parse_device_status(line: str) -> Optional[str]:
    """Parse a single line from `adb devices` output.

    Returns the serial string if device found, or None.
    """
    parts = line.split()
    if len(parts) >= 2 and parts[1] in ("device", "offline", "unauthorized"):
        return parts[0]
    return None


def parse_adb_devices_output(output: str) -> list[tuple[str, str]]:
    """Parse full `adb devices` output.

    Returns list of (serial, status_string) tuples.
    Skips the header line.
    """
    results: list[tuple[str, str]] = []
    for line in output.strip().splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            results.append((parts[0], parts[1]))
    return results


def get_device_status(devices: list[tuple[str, str]]) -> DeviceStatus:
    """Determine overall device status from parsed adb devices output."""
    if not devices:
        return DeviceStatus.NO_DEVICE

    serial, status = devices[0]
    if status == "device":
        return DeviceStatus.ONLINE
    elif status == "offline":
        return DeviceStatus.OFFLINE
    elif status == "unauthorized":
        return DeviceStatus.UNAUTHORIZED
    else:
        return DeviceStatus.OFFLINE


async def run_adb(
    *args: str,
    serial: Optional[str] = None,
    timeout: float = 10.0,
) -> tuple[int, str, str]:
    """Run an ADB command asynchronously.

    Returns (returncode, stdout, stderr).
    """
    cmd = ["adb"]
    if serial:
        cmd += ["-s", serial]
    cmd += list(args)

    log.debug("Running: %s", " ".join(cmd))
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=timeout
        )
        return (
            proc.returncode or 0,
            stdout.decode(errors="replace").strip(),
            stderr.decode(errors="replace").strip(),
        )
    except asyncio.TimeoutError:
        log.warning("ADB command timed out: %s", " ".join(cmd))
        proc.kill()
        return (-1, "", "timeout")
    except FileNotFoundError:
        log.error("adb binary not found in PATH")
        return (-1, "", "adb not found")
    except Exception as exc:
        log.error("ADB command failed: %s", exc)
        return (-1, "", str(exc))


async def shell(
    *args: str,
    serial: Optional[str] = None,
    timeout: float = 10.0,
) -> tuple[int, str, str]:
    """Run `adb shell <args>` asynchronously."""
    return await run_adb("shell", *args, serial=serial, timeout=timeout)


async def shell_su(
    *args: str,
    serial: Optional[str] = None,
    timeout: float = 10.0,
) -> tuple[int, str, str]:
    """Run `adb shell su -c '<args>'` for root commands."""
    cmd_str = " ".join(args)
    return await shell("su", "-c", cmd_str, serial=serial, timeout=timeout)


async def detect_device() -> tuple[DeviceStatus, Optional[str]]:
    """Detect ADB device status.

    Returns (DeviceStatus, serial_or_none).
    """
    rc, out, err = await run_adb("devices")
    if rc != 0:
        return DeviceStatus.NO_DEVICE, None

    devices = parse_adb_devices_output(out)
    status = get_device_status(devices)

    serial = devices[0][0] if devices else None
    return status, serial


async def shell_exec_out(*args: str, serial: Optional[str] = None) -> bytes:
    """Run `adb exec-out <args>` and return raw stdout bytes.

    Used for binary data like screenshots.
    """
    cmd = ["adb"]
    if serial:
        cmd += ["-s", serial]
    cmd += ["exec-out"] + list(args)

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=15.0)
        return stdout
    except Exception:
        return b""
