"""Logcat — launch adb logcat in a separate terminal window."""

from __future__ import annotations

import asyncio
import logging
import shutil

log = logging.getLogger(__name__)

TERMINAL_EMULATORS = [
    ("xterm", ["-e", "adb", "logcat"]),
    ("xfce4-terminal", ["-e", "adb", "logcat"]),
    ("gnome-terminal", ["--", "adb", "logcat"]),
    ("konsole", ["-e", "adb", "logcat"]),
    ("alacritty", ["-e", "adb", "logcat"]),
    ("kitty", ["-e", "adb", "logcat"]),
]


def _find_terminal() -> str | None:
    """Find an available terminal emulator."""
    for name, _ in TERMINAL_EMULATORS:
        if shutil.which(name):
            return name
    return None


async def launch_logcat(serial: str | None = None) -> tuple[bool, str]:
    """Launch logcat in a new terminal window.

    Returns (success, message).
    """
    term = _find_terminal()
    if not term:
        return False, "No terminal emulator found.\nOpen a terminal and run:\n  adb logcat"

    adb_cmd = ["adb"]
    if serial:
        adb_cmd += ["-s", serial]
    adb_cmd += ["logcat"]

    # Find the args for the chosen terminal
    for name, template in TERMINAL_EMULATORS:
        if name == term:
            args = template
            # Replace the "adb" part with full adb command
            if args[-1] == "logcat":
                args = args[:-1] + adb_cmd
            break
    else:
        args = adb_cmd

    try:
        proc = await asyncio.create_subprocess_exec(
            term, *args,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        log.info("Logcat terminal launched with PID %d", proc.pid)
        return True, "Logcat launched."
    except Exception as exc:
        return False, f"Failed to launch logcat: {exc}"
