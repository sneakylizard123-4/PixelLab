"""Battery monitoring — percentage, charging status, temperature."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from pixel_lab.adb import shell

log = logging.getLogger(__name__)

BATTERY_STATUS_MAP = {
    1: "Unknown",
    2: "Charging",
    3: "Discharging",
    4: "Not charging",
    5: "Full",
}


@dataclass
class BatteryInfo:
    percentage: int = -1
    status_text: str = "Unknown"
    temperature_c: float = -1.0

    @property
    def is_valid(self) -> bool:
        return self.percentage >= 0


def _parse_battery_output(output: str) -> dict[str, str]:
    """Parse key:value lines from `dumpsys battery`."""
    info: dict[str, str] = {}
    for line in output.splitlines():
        line = line.strip()
        if ":" in line:
            key, _, value = line.partition(":")
            info[key.strip()] = value.strip()
    return info


def _parse_status_code(raw: str) -> str:
    try:
        code = int(raw)
    except (ValueError, TypeError):
        return "Unknown"
    return BATTERY_STATUS_MAP.get(code, "Unknown")


def _parse_temperature(raw: str) -> float:
    """Android reports temperature in tenths of a degree C."""
    try:
        tenths = int(raw)
        return round(tenths / 10.0, 1)
    except (ValueError, TypeError):
        return -1.0


async def fetch_battery_info(serial: str) -> BatteryInfo:
    rc, out, _ = await shell(
        "dumpsys", "battery", serial=serial
    )
    if rc != 0 or not out:
        return BatteryInfo()

    parsed = _parse_battery_output(out)

    percentage = -1
    level = parsed.get("level")
    if level:
        try:
            percentage = int(level)
        except ValueError:
            pass

    status_text = _parse_status_code(parsed.get("status", ""))
    temperature = _parse_temperature(parsed.get("temperature", ""))

    return BatteryInfo(
        percentage=percentage,
        status_text=status_text,
        temperature_c=temperature,
    )
