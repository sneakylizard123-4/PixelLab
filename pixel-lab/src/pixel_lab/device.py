"""Device identity — model, Android version, root detection."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from pixel_lab.adb import shell, shell_su

log = logging.getLogger(__name__)


@dataclass
class DeviceInfo:
    model: str = "Unknown"
    android_version: str = "Unknown"
    serial: str = "Unknown"
    root_available: bool = False


async def get_model(serial: str) -> str:
    rc, out, _ = await shell(
        "getprop", "ro.product.model", serial=serial
    )
    return out if rc == 0 and out else "Unknown"


async def get_android_version(serial: str) -> str:
    rc, out, _ = await shell(
        "getprop", "ro.build.version.release", serial=serial
    )
    return out if rc == 0 and out else "Unknown"


async def check_root(serial: str) -> bool:
    """Check if root access is available via su -c id."""
    try:
        rc, out, _ = await shell_su("id", serial=serial, timeout=5.0)
        return rc == 0 and "uid=0" in out
    except Exception:
        return False


async def fetch_device_info(serial: str) -> DeviceInfo:
    """Fetch all device identity info concurrently."""
    model_task = get_model(serial)
    version_task = get_android_version(serial)
    root_task = check_root(serial)

    model, version, root = await asyncio.gather(
        model_task, version_task, root_task
    )

    return DeviceInfo(
        model=model,
        android_version=version,
        serial=serial,
        root_available=root,
    )
