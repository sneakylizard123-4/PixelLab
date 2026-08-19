"""Screen Test experiment — monitor display properties."""

from __future__ import annotations

from pixel_lab.experiments import Experiment


class ScreenExperiment(Experiment):
    name = "Screen Test"
    description = "Monitor display resolution, refresh rate, and screen state."
    duration_seconds = 300.0
    collect_interval = 2.0

    async def setup(self, client) -> None:
        pass

    async def collect(self, client) -> dict[str, str]:
        display = await client.get_display_info()

        # Get screen on/off state
        rc, out, _ = await client.shell_cmd(
            "dumpsys", "power"
        )
        screen_state = "Unknown"
        if rc == 0 and out:
            for line in out.splitlines():
                if "mWakefulness" in line:
                    if "Awake" in line:
                        screen_state = "On"
                    elif "Asleep" in line:
                        screen_state = "Off"
                    elif "Dreaming" in line:
                        screen_state = "Dream"
                    break

        return {
            "resolution": display.get("resolution", "Unknown"),
            "density": display.get("density", "Unknown"),
            "refresh_rate": display.get("refresh_rate", "Unknown"),
            "screen_state": screen_state,
        }
