"""Network Monitor experiment — record network interface stats."""

from __future__ import annotations

import time

from pixel_lab.experiments import Experiment


class NetworkExperiment(Experiment):
    name = "Network Monitor"
    description = "Record RX/TX bytes, rates, interface, and IP."
    duration_seconds = 300.0

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._prev_rx = 0
        self._prev_tx = 0
        self._prev_time = 0.0

    async def setup(self, client) -> None:
        stats = await client.get_network_stats()
        self._prev_time = time.monotonic()
        for ns in stats:
            if ns.interface == "wlan0" or (not self._prev_rx and ns.rx_bytes):
                self._prev_rx = ns.rx_bytes
                self._prev_tx = ns.tx_bytes
                break

    async def collect(self, client) -> dict[str, str]:
        stats = await client.get_network_stats()
        now = time.monotonic()
        dt = now - self._prev_time if self._prev_time else 1.0

        result: dict[str, str] = {}
        for ns in stats:
            if ns.interface not in ("wlan0", "rmnet_data0", "ccmni0"):
                if ns != stats[0]:
                    continue

            rx_rate = 0.0
            tx_rate = 0.0
            if self._prev_rx > 0 and dt > 0:
                rx_rate = max(0.0, (ns.rx_bytes - self._prev_rx) / dt)
                tx_rate = max(0.0, (ns.tx_bytes - self._prev_tx) / dt)

            result[f"{ns.interface}_rx"] = str(ns.rx_bytes)
            result[f"{ns.interface}_tx"] = str(ns.tx_bytes)
            result[f"{ns.interface}_rx_rate"] = f"{rx_rate:.0f}"
            result[f"{ns.interface}_tx_rate"] = f"{tx_rate:.0f}"
            result[f"{ns.interface}_ip"] = ns.ip_address
            result[f"{ns.interface}_state"] = ns.state

        self._prev_rx = sum(ns.rx_bytes for ns in stats)
        self._prev_tx = sum(ns.tx_bytes for ns in stats)
        self._prev_time = now

        return result
