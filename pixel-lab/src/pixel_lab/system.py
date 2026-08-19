"""System monitoring — CPU utilization, RAM usage, uptime."""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass

from pixel_lab.adb import shell

log = logging.getLogger(__name__)


@dataclass
class SystemInfo:
    cpu_percent: float = 0.0
    ram_used_gb: float = 0.0
    ram_total_gb: float = 0.0
    uptime_text: str = "Unknown"


def _parse_uptime(output: str) -> str:
    """Parse `uptime` output into human-readable format.

    Android uptime output example: " 12:34:56 up 3:42, ..."
    or from /proc/uptime: "12345.67 ..."
    """
    output = output.strip()

    # Try /proc/uptime format: "12345.67 23456.78"
    try:
        secs = float(output.split()[0])
        return _seconds_to_uptime(int(secs))
    except (ValueError, IndexError):
        pass

    # Try `uptime` command output: " up 3:42, ..."
    m = re.search(r"up\s+(\d+):(\d+)", output)
    if m:
        hours = int(m.group(1))
        mins = int(m.group(2))
        if hours >= 24:
            days = hours // 24
            hours = hours % 24
            return f"{days}d {hours}h {mins}m"
        return f"{hours}h {mins}m"

    return output or "Unknown"


def _seconds_to_uptime(secs: int) -> str:
    days = secs // 86400
    hours = (secs % 86400) // 3600
    minutes = (secs % 3600) // 60
    if days > 0:
        return f"{days}d {hours}h {minutes}m"
    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def _parse_meminfo(output: str) -> tuple[float, float]:
    """Parse `cat /proc/meminfo` for total and available memory.

    Returns (used_gb, total_gb).
    """
    total_kb = 0
    available_kb = 0
    for line in output.splitlines():
        if line.startswith("MemTotal:"):
            total_kb = _extract_kb(line)
        elif line.startswith("MemAvailable:"):
            available_kb = _extract_kb(line)

    total_gb = round(total_kb / (1024 * 1024), 1) if total_kb else 0.0
    used_gb = round((total_kb - available_kb) / (1024 * 1024), 1) if total_kb and available_kb else 0.0
    return used_gb, total_gb


def _extract_kb(line: str) -> int:
    """Extract the first numeric value (in kB) from a meminfo line."""
    parts = line.split()
    for part in parts:
        try:
            return int(part)
        except ValueError:
            continue
    return 0


async def fetch_system_info(serial: str) -> SystemInfo:
    """Fetch CPU, RAM, and uptime concurrently."""
    cpu_task = _fetch_cpu(serial)
    mem_task = _fetch_memory(serial)
    uptime_task = _fetch_uptime(serial)

    cpu, (ram_used, ram_total), uptime = await asyncio.gather(
        cpu_task, mem_task, uptime_task
    )

    return SystemInfo(
        cpu_percent=cpu,
        ram_used_gb=ram_used,
        ram_total_gb=ram_total,
        uptime_text=uptime,
    )


async def _fetch_cpu(serial: str) -> float:
    """Get CPU utilization by sampling /proc/stat twice."""
    return await _cpu_from_proc_stat(serial)


async def _cpu_from_proc_stat(serial: str) -> float:
    """Sample /proc/stat twice with a brief delay for CPU %."""
    def parse_stat(output: str) -> tuple[int, int]:
        for line in output.splitlines():
            if line.startswith("cpu "):
                parts = line.split()[1:]
                vals = [int(x) for x in parts if x.isdigit()]
                if len(vals) >= 4:
                    # user, nice, system, idle, iowait, irq, softirq, steal
                    idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
                    total = sum(vals)
                    return idle, total
        return 0, 1

    rc1, out1, _ = await shell("cat", "/proc/stat", serial=serial)
    if rc1 != 0:
        return 0.0

    await asyncio.sleep(0.5)
    rc2, out2, _ = await shell("cat", "/proc/stat", serial=serial)
    if rc2 != 0:
        return 0.0

    idle1, total1 = parse_stat(out1)
    idle2, total2 = parse_stat(out2)

    idle_d = idle2 - idle1
    total_d = total2 - total1

    if total_d == 0:
        return 0.0

    return round(100.0 * (1.0 - idle_d / total_d), 1)


async def _fetch_memory(serial: str) -> tuple[float, float]:
    """Fetch used and total RAM in GB."""
    # Try /proc/meminfo first (no root needed)
    rc, out, _ = await shell(
        "cat", "/proc/meminfo", serial=serial
    )
    if rc == 0 and out:
        used, total = _parse_meminfo(out)
        if total > 0:
            return used, total

    # Fallback: use free
    rc, out, _ = await shell("free", "-m", serial=serial)
    if rc == 0:
        for line in out.splitlines():
            if line.lower().startswith("mem:"):
                parts = line.split()
                if len(parts) >= 3:
                    total_mb = int(parts[1])
                    used_mb = int(parts[2])
                    return round(used_mb / 1024, 1), round(total_mb / 1024, 1)

    return 0.0, 0.0


async def _fetch_uptime(serial: str) -> str:
    """Fetch device uptime without root."""
    # Try /proc/uptime first (no root needed)
    rc, out, _ = await shell("cat", "/proc/uptime", serial=serial)
    if rc == 0 and out:
        result = _parse_uptime(out)
        if result != "Unknown":
            return result

    # Fallback: uptime command
    rc, out, _ = await shell("uptime", serial=serial)
    return _parse_uptime(out)
