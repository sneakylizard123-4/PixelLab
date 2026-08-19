"""Rolling metric history with configurable duration."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field


@dataclass
class MetricPoint:
    timestamp: float
    value: float


class MetricHistory:
    """Rolling window of metric data points."""

    def __init__(self, max_duration: int = 300) -> None:
        self.max_duration = max_duration
        self._points: deque[MetricPoint] = deque()

    def add(self, value: float) -> None:
        now = time.monotonic()
        self._points.append(MetricPoint(timestamp=now, value=value))
        self._prune(now)

    def _prune(self, now: float) -> None:
        cutoff = now - self.max_duration
        while self._points and self._points[0].timestamp < cutoff:
            self._points.popleft()

    @property
    def values(self) -> list[float]:
        return [p.value for p in self._points]

    @property
    def latest(self) -> float:
        return self._points[-1].value if self._points else 0.0

    @property
    def min_val(self) -> float:
        return min((p.value for p in self._points), default=0.0)

    @property
    def max_val(self) -> float:
        return max((p.value for p in self._points), default=0.0)

    @property
    def avg(self) -> float:
        if not self._points:
            return 0.0
        return round(sum(p.value for p in self._points) / len(self._points), 1)

    def clear(self) -> None:
        self._points.clear()

    def __len__(self) -> int:
        return len(self._points)


class MetricsStore:
    """Stores multiple metric histories."""

    def __init__(self, max_duration: int = 300) -> None:
        self.max_duration = max_duration
        self.cpu = MetricHistory(max_duration)
        self.ram = MetricHistory(max_duration)
        self.battery = MetricHistory(max_duration)
        self.temperature = MetricHistory(max_duration)
        self.network_rx = MetricHistory(max_duration)
        self.network_tx = MetricHistory(max_duration)

    def update(
        self,
        cpu: float = 0.0,
        ram: float = 0.0,
        battery: float = 0.0,
        temperature: float = 0.0,
        network_rx: float = 0.0,
        network_tx: float = 0.0,
    ) -> None:
        self.cpu.add(cpu)
        self.ram.add(ram)
        self.battery.add(battery)
        self.temperature.add(temperature)
        self.network_rx.add(network_rx)
        self.network_tx.add(network_tx)

    def clear(self) -> None:
        self.cpu.clear()
        self.ram.clear()
        self.battery.clear()
        self.temperature.clear()
        self.network_rx.clear()
        self.network_tx.clear()
