"""Screenshot capture — saves PNG to host via adb exec-out screencap -p."""

from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path

from pixel_lab.adb import shell_exec_out

log = logging.getLogger(__name__)

SCREENSHOT_DIR = Path(__file__).resolve().parent.parent.parent / "screenshots"


async def capture_screenshot(serial: str) -> str:
    """Capture a screenshot and save it to the screenshots directory.

    Returns the saved file path, or an error message.
    """
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = SCREENSHOT_DIR / f"{timestamp}.png"

    log.debug("Capturing screenshot to %s", filename)
    data = await shell_exec_out("screencap", "-p", serial=serial)

    if not data:
        return "Screenshot failed — no data received from device."

    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return "Screenshot failed — invalid PNG data."

    try:
        filename.write_bytes(data)
        return f"Saved: {filename}"
    except OSError as exc:
        return f"Screenshot save failed: {exc}"


def get_screenshot_dir() -> Path:
    return SCREENSHOT_DIR
