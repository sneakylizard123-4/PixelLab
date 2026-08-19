"""Experiment framework — base class and lifecycle management."""

from __future__ import annotations

import abc
import asyncio
import csv
import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


@dataclass
class ExperimentMeta:
    name: str
    description: str
    start_time: str = ""
    end_time: str = ""
    duration_seconds: float = 0.0
    device_model: str = ""
    android_version: str = ""
    status: str = "idle"  # idle, running, completed, interrupted
    config: dict[str, Any] = field(default_factory=dict)


class Experiment(abc.ABC):
    """Base class for all experiments."""

    name: str = "Base Experiment"
    description: str = ""
    duration_seconds: float = 300.0  # default 5 minutes
    collect_interval: float = 1.0

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}
        self._running = False
        self._start_time: datetime | None = None
        self._data: list[dict[str, Any]] = []
        self._stop_event = asyncio.Event()

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def elapsed(self) -> float:
        if self._start_time is None:
            return 0.0
        return (datetime.now() - self._start_time).total_seconds()

    @property
    def progress(self) -> float:
        if self.duration_seconds <= 0:
            return 0.0
        return min(100.0, (self.elapsed / self.duration_seconds) * 100.0)

    @abc.abstractmethod
    async def setup(self, client: Any) -> None:
        """Prepare the experiment. Called once before start."""

    @abc.abstractmethod
    async def collect(self, client: Any) -> dict[str, Any]:
        """Collect one data point. Called periodically."""

    async def teardown(self, client: Any) -> None:
        """Clean up after experiment. Called once after stop."""

    async def start(self, client: Any) -> None:
        """Start the experiment."""
        self._running = True
        self._start_time = datetime.now()
        self._data.clear()
        self._stop_event.clear()
        await self.setup(client)
        log.info("Experiment '%s' started", self.name)

    async def run_loop(self, client: Any) -> None:
        """Main experiment loop — collects data until stopped or duration exceeded."""
        while self._running and not self._stop_event.is_set():
            if self.duration_seconds > 0 and self.elapsed >= self.duration_seconds:
                break
            try:
                point = await self.collect(client)
                if point:
                    point["timestamp"] = datetime.now().isoformat()
                    point["elapsed"] = round(self.elapsed, 1)
                    self._data.append(point)
            except Exception as exc:
                log.error("Collection error in '%s': %s", self.name, exc)
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(), timeout=self.collect_interval
                )
                break  # stop_event was set
            except asyncio.TimeoutError:
                pass

    async def stop(self, client: Any) -> None:
        """Stop the experiment."""
        self._running = False
        self._stop_event.set()
        await self.teardown(client)
        log.info("Experiment '%s' stopped", self.name)

    def get_status(self) -> dict[str, Any]:
        """Get current experiment status for UI display."""
        return {
            "name": self.name,
            "running": self._running,
            "elapsed": round(self.elapsed, 1),
            "duration": self.duration_seconds,
            "progress": round(self.progress, 1),
            "data_points": len(self._data),
        }

    def get_live_metrics(self) -> dict[str, str]:
        """Get latest metrics for live display. Override in subclasses."""
        if self._data:
            return self._data[-1]
        return {}

    @property
    def data(self) -> list[dict[str, Any]]:
        return self._data


def save_experiment_results(
    experiment: Experiment,
    experiment_dir: str,
    meta: ExperimentMeta | None = None,
) -> Path:
    """Save experiment results to disk."""
    base_dir = Path(experiment_dir)
    date_str = datetime.now().strftime("%Y-%m-%d")
    exp_name = experiment.name.lower().replace(" ", "-")
    result_dir = base_dir / date_str / exp_name
    result_dir.mkdir(parents=True, exist_ok=True)

    # Save metadata
    if meta is None:
        meta = ExperimentMeta(
            name=experiment.name,
            description=experiment.description,
        )
    meta.start_time = experiment._start_time.isoformat() if experiment._start_time else ""
    meta.end_time = datetime.now().isoformat()
    meta.duration_seconds = experiment.elapsed
    if meta.status != "interrupted":
        meta.status = "completed"
    meta.config = experiment.config

    (result_dir / "metadata.json").write_text(
        json.dumps(asdict(meta), indent=2)
    )

    # Save CSV data
    if experiment.data:
        keys = list(experiment.data[0].keys())
        with open(result_dir / "data.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(experiment.data)

    return result_dir


def load_experiment_history(experiment_dir: str) -> list[dict[str, Any]]:
    """Load all experiment results from disk."""
    base = Path(experiment_dir)
    if not base.exists():
        return []

    results = []
    for meta_file in sorted(base.rglob("metadata.json"), reverse=True):
        try:
            data = json.loads(meta_file.read_text())
            data["_path"] = str(meta_file.parent)
            results.append(data)
        except Exception:
            continue
    return results
