"""CPU Monitor experiment — observational CPU/RAM/temp/battery tracking."""

from __future__ import annotations

from pixel_lab.experiments import Experiment


class CPUExperiment(Experiment):
    name = "CPU Monitor"
    description = "Monitor CPU utilization, RAM, temperature, and battery."
    duration_seconds = 300.0

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._prev_rx = 0
        self._prev_tx = 0

    async def setup(self, client) -> None:
        pass

    async def collect(self, client) -> dict[str, str]:
        battery = await client.get_battery()
        cpu = await client.get_cpu_percent()
        ram_used, ram_total = await client.get_memory()
        uptime = await client.get_uptime()

        ram_pct = (ram_used / ram_total * 100) if ram_total > 0 else 0.0

        return {
            "cpu_percent": str(cpu),
            "ram_percent": f"{ram_pct:.1f}",
            "ram_used": f"{ram_used}",
            "ram_total": f"{ram_total}",
            "battery_percent": str(battery.percentage),
            "battery_temp": str(battery.temperature_c),
            "battery_status": battery.status_text,
            "uptime": uptime,
        }
