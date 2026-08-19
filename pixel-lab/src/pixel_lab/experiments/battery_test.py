"""Battery Test experiment — monitor battery metrics without stressing."""

from __future__ import annotations

from pixel_lab.experiments import Experiment


class BatteryExperiment(Experiment):
    name = "Battery Test"
    description = (
        "Monitor battery percentage, temperature, charging state, "
        "voltage, and current. No intentional discharge."
    )
    duration_seconds = 1800.0  # 30 min default

    async def setup(self, client) -> None:
        pass

    async def collect(self, client) -> dict[str, str]:
        battery = await client.get_battery()
        return {
            "battery_percent": str(battery.percentage),
            "battery_temp": str(battery.temperature_c),
            "battery_status": battery.status_text,
            "voltage_uv": str(battery.voltage_uv),
            "current_ua": str(battery.current_ua),
        }
