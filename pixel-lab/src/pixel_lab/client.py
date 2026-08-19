"""ADBClient — centralized ADB abstraction with caching and higher-level methods."""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from typing import Optional

from pixel_lab.adb import (
    DeviceStatus,
    detect_device,
    run_adb,
    shell,
    shell_su,
    shell_exec_out,
)

log = logging.getLogger(__name__)


@dataclass
class BatteryData:
    percentage: int = -1
    status_text: str = "Unknown"
    temperature_c: float = -1.0
    voltage_uv: int = -1
    current_ua: int = -1

    @property
    def is_valid(self) -> bool:
        return self.percentage >= 0


@dataclass
class NetworkStats:
    interface: str = ""
    ip_address: str = ""
    state: str = ""
    rx_bytes: int = 0
    tx_bytes: int = 0
    rx_rate_bps: float = 0.0
    tx_rate_bps: float = 0.0


@dataclass
class ProcessEntry:
    pid: int = 0
    name: str = ""
    cpu_percent: float = 0.0
    ram_kb: int = 0


@dataclass
class ThermalZone:
    name: str = ""
    zone_type: str = ""
    temperature_c: float = -1.0


@dataclass
class StorageInfo:
    total_gb: float = 0.0
    used_gb: float = 0.0
    free_gb: float = 0.0


BATTERY_STATUS_MAP = {
    1: "Unknown",
    2: "Charging",
    3: "Discharging",
    4: "Not charging",
    5: "Full",
}


class ADBClient:
    """Centralized ADB interface with caching for slow-changing data."""

    def __init__(self, serial: str | None = None) -> None:
        self.serial = serial
        self._property_cache: dict[str, str] = {}
        self._root_cache: bool | None = None

    def set_serial(self, serial: str | None) -> None:
        self.serial = serial
        self._property_cache.clear()
        self._root_cache = None

    async def is_connected(self) -> tuple[DeviceStatus, str | None]:
        status, serial = await detect_device()
        if status == DeviceStatus.ONLINE and serial:
            self.set_serial(serial)
        return status, serial

    async def get_prop(self, prop: str) -> str:
        if prop in self._property_cache:
            return self._property_cache[prop]
        rc, out, _ = await shell("getprop", prop, serial=self.serial)
        val = out if rc == 0 and out else "Unknown"
        self._property_cache[prop] = val
        return val

    async def shell_cmd(self, *args: str, timeout: float = 10.0) -> tuple[int, str, str]:
        return await shell(*args, serial=self.serial, timeout=timeout)

    async def shell_root(self, *args: str, timeout: float = 5.0) -> tuple[int, str, str]:
        return await shell_su(*args, serial=self.serial, timeout=timeout)

    async def exec_out(self, *args: str) -> bytes:
        return await shell_exec_out(*args, serial=self.serial)

    async def reboot(self) -> None:
        await run_adb("reboot", serial=self.serial)

    async def check_root(self) -> bool:
        if self._root_cache is not None:
            return self._root_cache
        try:
            rc, out, _ = await self.shell_root("id")
            self._root_cache = rc == 0 and "uid=0" in out
        except Exception:
            self._root_cache = False
        return self._root_cache

    async def get_model(self) -> str:
        return await self.get_prop("ro.product.model")

    async def get_manufacturer(self) -> str:
        return await self.get_prop("ro.product.manufacturer")

    async def get_codename(self) -> str:
        return await self.get_prop("ro.product.device")

    async def get_soc(self) -> str:
        return await self.get_prop("ro.board.platform")

    async def get_android_version(self) -> str:
        return await self.get_prop("ro.build.version.release")

    async def get_sdk_version(self) -> str:
        return await self.get_prop("ro.build.version.sdk")

    async def get_build_id(self) -> str:
        return await self.get_prop("ro.build.display.id")

    async def get_fingerprint(self) -> str:
        return await self.get_prop("ro.build.fingerprint")

    async def get_kernel_version(self) -> str:
        rc, out, _ = await self.shell_cmd("uname", "-r")
        return out if rc == 0 and out else "Unknown"

    async def get_security_patch(self) -> str:
        return await self.get_prop("ro.build.version.security_patch")

    async def get_battery(self) -> BatteryData:
        rc, out, _ = await self.shell_cmd("dumpsys", "battery")
        if rc != 0 or not out:
            return BatteryData()

        info: dict[str, str] = {}
        for line in out.splitlines():
            line = line.strip()
            if ":" in line:
                key, _, val = line.partition(":")
                info[key.strip()] = val.strip()

        percentage = -1
        try:
            percentage = int(info.get("level", "-1"))
        except ValueError:
            pass

        status_code = -1
        try:
            status_code = int(info.get("status", "-1"))
        except ValueError:
            pass

        temperature = -1.0
        try:
            temperature = round(int(info["temperature"]) / 10.0, 1)
        except (ValueError, KeyError):
            pass

        voltage = -1
        try:
            voltage = int(info.get("voltage", "-1"))
        except ValueError:
            pass

        current = -1
        try:
            current = int(info.get("current_now", "-1"))
        except ValueError:
            pass

        return BatteryData(
            percentage=percentage,
            status_text=BATTERY_STATUS_MAP.get(status_code, "Unknown"),
            temperature_c=temperature,
            voltage_uv=voltage,
            current_ua=current,
        )

    async def get_cpu_percent(self) -> float:
        """Sample /proc/stat twice with a brief delay."""
        def parse_stat(output: str) -> tuple[int, int]:
            for line in output.splitlines():
                if line.startswith("cpu "):
                    parts = line.split()[1:]
                    vals = [int(x) for x in parts if x.isdigit()]
                    if len(vals) >= 4:
                        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
                        total = sum(vals)
                        return idle, total
            return 0, 1

        rc1, out1, _ = await self.shell_cmd("cat", "/proc/stat")
        if rc1 != 0:
            return 0.0

        await asyncio.sleep(0.5)
        rc2, out2, _ = await self.shell_cmd("cat", "/proc/stat")
        if rc2 != 0:
            return 0.0

        idle1, total1 = parse_stat(out1)
        idle2, total2 = parse_stat(out2)
        idle_d = idle2 - idle1
        total_d = total2 - total1
        if total_d == 0:
            return 0.0
        return round(100.0 * (1.0 - idle_d / total_d), 1)

    async def get_memory(self) -> tuple[float, float]:
        """Returns (used_gb, total_gb)."""
        rc, out, _ = await self.shell_cmd("cat", "/proc/meminfo")
        if rc == 0 and out:
            total_kb = 0
            available_kb = 0
            for line in out.splitlines():
                if line.startswith("MemTotal:"):
                    total_kb = self._extract_kb(line)
                elif line.startswith("MemAvailable:"):
                    available_kb = self._extract_kb(line)
            if total_kb > 0:
                total = round(total_kb / (1024 * 1024), 1)
                used = round((total_kb - available_kb) / (1024 * 1024), 1) if available_kb else 0.0
                return used, total
        return 0.0, 0.0

    async def get_uptime(self) -> str:
        rc, out, _ = await self.shell_cmd("cat", "/proc/uptime")
        if rc == 0 and out:
            try:
                secs = int(float(out.split()[0]))
                return self._seconds_to_uptime(secs)
            except (ValueError, IndexError):
                pass
        rc, out, _ = await self.shell_cmd("uptime")
        m = re.search(r"up\s+(\d+):(\d+)", out or "")
        if m:
            h, mi = int(m.group(1)), int(m.group(2))
            return f"{h}h {mi}m" if h < 24 else f"{h // 24}d {h % 24}h {mi}m"
        return "Unknown"

    async def get_storage(self) -> StorageInfo:
        rc, out, _ = await self.shell_cmd("df", "/data")
        if rc != 0 or not out:
            return StorageInfo()
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 4:
                try:
                    total_kb = int(parts[1])
                    used_kb = int(parts[2])
                    avail_kb = int(parts[3])
                    return StorageInfo(
                        total_gb=round(total_kb / (1024 * 1024), 1),
                        used_gb=round(used_kb / (1024 * 1024), 1),
                        free_gb=round(avail_kb / (1024 * 1024), 1),
                    )
                except (ValueError, IndexError):
                    continue
        return StorageInfo()

    async def get_display_info(self) -> dict[str, str]:
        info: dict[str, str] = {}
        rc, out, _ = await self.shell_cmd("wm", "size")
        if rc == 0 and out:
            info["resolution"] = out.split(":")[-1].strip() if ":" in out else out
        rc, out, _ = await self.shell_cmd("wm", "density")
        if rc == 0 and out:
            info["density"] = out.split(":")[-1].strip() if ":" in out else out
        rc, out, _ = await self.shell_cmd(
            "dumpsys", "SurfaceFlinger", "--display-id"
        )
        # Try to get refresh rate
        rc, out, _ = await self.shell_cmd(
            "dumpsys", "display"
        )
        if rc == 0 and out:
            for line in out.splitlines():
                if "mRefreshRate" in line or "refresh rate" in line.lower():
                    m = re.search(r"(\d+\.?\d*)\s*Hz", line)
                    if m:
                        info["refresh_rate"] = f"{m.group(1)} Hz"
                        break
        return info

    async def get_network_stats(self) -> list[NetworkStats]:
        """Get network interface stats without root."""
        stats: list[NetworkStats] = []

        rc, out, _ = await self.shell_cmd("cat", "/proc/net/if_inet6")
        interfaces_rc, interfaces_out, _ = await self.shell_cmd(
            "ls", "/sys/class/net"
        )
        if interfaces_rc != 0 or not interfaces_out:
            return stats

        for iface in interfaces_out.splitlines():
            iface = iface.strip()
            if not iface or iface == "lo":
                continue

            ns = NetworkStats(interface=iface)

            # Get IP
            rc, out, _ = await self.shell_cmd(
                "ip", "addr", "show", iface
            )
            if rc == 0 and out:
                m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", out)
                if m:
                    ns.ip_address = m.group(1)
                ns.state = "UP" if "state UP" in out else "DOWN"

            # Get RX/TX bytes
            rc, out, _ = await self.shell_cmd(
                "cat", f"/sys/class/net/{iface}/statistics/rx_bytes"
            )
            if rc == 0 and out:
                try:
                    ns.rx_bytes = int(out)
                except ValueError:
                    pass

            rc, out, _ = await self.shell_cmd(
                "cat", f"/sys/class/net/{iface}/statistics/tx_bytes"
            )
            if rc == 0 and out:
                try:
                    ns.tx_bytes = int(out)
                except ValueError:
                    pass

            stats.append(ns)

        return stats

    async def get_processes(self) -> list[ProcessEntry]:
        """Get process list using ps."""
        rc, out, _ = await self.shell_cmd(
            "ps", "-A", "-o", "PID,RSSNAME,CPU,RSS", "-w", timeout=8.0
        )
        procs: list[ProcessEntry] = []
        if rc != 0 or not out:
            # Fallback: simpler ps
            rc, out, _ = await self.shell_cmd("ps", "aux", timeout=8.0)
            if rc != 0 or not out:
                return procs
            for line in out.splitlines()[1:]:
                parts = line.split(None, 10)
                if len(parts) >= 11:
                    try:
                        procs.append(ProcessEntry(
                            pid=int(parts[1]),
                            name=parts[10][:30],
                            cpu_percent=float(parts[2]),
                            ram_kb=int(parts[5]),
                        ))
                    except (ValueError, IndexError):
                        continue
            return procs

        for line in out.splitlines()[1:]:
            parts = line.split(None, 3)
            if len(parts) >= 4:
                try:
                    pid = int(parts[0])
                    cpu = float(parts[2])
                    ram = int(parts[3])
                    name = parts[1][:30] if len(parts) > 1 else "?"
                    procs.append(ProcessEntry(
                        pid=pid, name=name, cpu_percent=cpu, ram_kb=ram
                    ))
                except (ValueError, IndexError):
                    continue
        return procs

    async def get_thermal_zones(self) -> list[ThermalZone]:
        """Discover and read thermal zones."""
        zones: list[ThermalZone] = []
        rc, out, _ = await self.shell_cmd(
            "ls", "/sys/class/thermal/"
        )
        if rc != 0 or not out:
            return zones

        zone_names = [
            z.strip() for z in out.splitlines() if z.strip().startswith("thermal_zone")
        ]

        for zone_name in sorted(zone_names):
            tz = ThermalZone(name=zone_name)

            rc, out, _ = await self.shell_cmd(
                "cat", f"/sys/class/thermal/{zone_name}/type"
            )
            if rc == 0 and out:
                tz.zone_type = out

            rc, out, _ = await self.shell_cmd(
                "cat", f"/sys/class/thermal/{zone_name}/temp"
            )
            if rc == 0 and out:
                try:
                    raw = int(out)
                    # Some zones report millidegrees
                    if raw > 1000:
                        tz.temperature_c = round(raw / 1000.0, 1)
                    else:
                        tz.temperature_c = round(raw / 10.0, 1)
                except ValueError:
                    pass

            zones.append(tz)

        return zones

    async def get_cpu_arch(self) -> str:
        rc, out, _ = await self.shell_cmd("uname", "-m")
        return out if rc == 0 and out else "Unknown"

    async def get_cpu_cores(self) -> str:
        rc, out, _ = await self.shell_cmd("nproc")
        return out if rc == 0 and out else "Unknown"

    async def get_bootloader(self) -> str:
        return await self.get_prop("ro.boot.bootloader")

    async def get_wlan_ip(self) -> str:
        rc, out, _ = await self.shell_cmd(
            "ip", "addr", "show", "wlan0"
        )
        if rc == 0 and out:
            m = re.search(r"inet\s+(\d+\.\d+\.\d+\.\d+)", out)
            if m:
                return m.group(1)
        return "N/A"

    @staticmethod
    def _extract_kb(line: str) -> int:
        parts = line.split()
        for part in parts:
            try:
                return int(part)
            except ValueError:
                continue
        return 0

    @staticmethod
    def _seconds_to_uptime(secs: int) -> str:
        d = secs // 86400
        h = (secs % 86400) // 3600
        m = (secs % 3600) // 60
        if d > 0:
            return f"{d}d {h}h {m}m"
        if h > 0:
            return f"{h}h {m}m"
        return f"{m}m"
