"""Thermal Monitor experiment — record all thermal zones."""

from __future__ import annotations

from pixel_lab.experiments import Experiment


class ThermalExperiment(Experiment):
    name = "Thermal Monitor"
    description = "Continuously record all available thermal zones."
    duration_seconds = 600.0

    async def setup(self, client) -> None:
        self._zones = await client.get_thermal_zones()

    async def collect(self, client) -> dict[str, str]:
        zones = await client.get_thermal_zones()
        result: dict[str, str] = {}
        for tz in zones:
            key = tz.zone_type or tz.name
            result[key] = str(tz.temperature_c)
        return result
