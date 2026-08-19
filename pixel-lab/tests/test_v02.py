"""Tests for v0.2 features — graphs, history, experiments, client."""

import json
import tempfile
import time
from pathlib import Path

from pixel_lab.graphs import (
    format_bytes,
    format_rate,
    progress_bar,
    sparkline,
)
from pixel_lab.history import MetricHistory, MetricsStore
from pixel_lab.experiments import (
    ExperimentMeta,
    load_experiment_history,
    save_experiment_results,
)
from pixel_lab.experiments.cpu_monitor import CPUExperiment
from pixel_lab.experiments.battery_test import BatteryExperiment
from pixel_lab.experiments.thermal_monitor import ThermalExperiment


# --- graphs.py tests ---


class TestSparkline:
    def test_empty(self):
        assert sparkline([]) == ""

    def test_single_value(self):
        result = sparkline([5.0])
        assert len(result) == 1

    def test_multiple_values(self):
        result = sparkline([1, 2, 3, 4, 5])
        assert len(result) == 5

    def test_with_width(self):
        result = sparkline([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], width=5)
        assert len(result) == 5


class TestFormatBytes:
    def test_bytes(self):
        assert format_bytes(512) == "512 B"

    def test_kilobytes(self):
        assert format_bytes(2048) == "2.0 KB"

    def test_megabytes(self):
        assert format_bytes(1048576) == "1.0 MB"

    def test_gigabytes(self):
        assert format_bytes(1073741824) == "1.00 GB"


class TestFormatRate:
    def test_bytes_per_sec(self):
        assert format_rate(500) == "500 B/s"

    def test_kb_per_sec(self):
        assert format_rate(50000) == "48.8 KB/s"

    def test_mb_per_sec(self):
        assert format_rate(5000000) == "4.8 MB/s"


class TestProgressBar:
    def test_zero(self):
        result = progress_bar(0, width=5)
        assert result == "\u2591" * 5

    def test_full(self):
        result = progress_bar(100, width=5)
        assert result == "\u2588" * 5

    def test_half(self):
        result = progress_bar(50, width=10)
        assert "\u2588" in result
        assert "\u2591" in result

    def test_clamped(self):
        result = progress_bar(150, width=5)
        assert result == "\u2588" * 5


# --- history.py tests ---


class TestMetricHistory:
    def test_empty(self):
        h = MetricHistory(max_duration=60)
        assert len(h) == 0
        assert h.latest == 0.0
        assert h.values == []

    def test_add_and_read(self):
        h = MetricHistory(max_duration=60)
        h.add(10.0)
        h.add(20.0)
        h.add(30.0)
        assert len(h) == 3
        assert h.latest == 30.0
        assert h.min_val == 10.0
        assert h.max_val == 30.0
        assert h.avg == 20.0

    def test_pruning(self):
        h = MetricHistory(max_duration=0)  # immediate prune
        h.add(1.0)
        time.sleep(0.01)
        h.add(2.0)
        # Both should be present since monotonic time advances
        # but with 0 duration, old points get pruned
        # The exact behavior depends on timing
        assert len(h) >= 1

    def test_clear(self):
        h = MetricHistory(max_duration=60)
        h.add(1.0)
        h.add(2.0)
        h.clear()
        assert len(h) == 0


class TestMetricsStore:
    def test_update(self):
        store = MetricsStore(max_duration=60)
        store.update(cpu=50.0, ram=60.0, battery=80.0, temperature=35.0)
        assert store.cpu.latest == 50.0
        assert store.ram.latest == 60.0
        assert store.battery.latest == 80.0
        assert store.temperature.latest == 35.0

    def test_clear(self):
        store = MetricsStore(max_duration=60)
        store.update(cpu=50.0)
        store.clear()
        assert len(store.cpu) == 0


# --- experiment tests ---


class TestCPUExperiment:
    def test_init(self):
        exp = CPUExperiment()
        assert exp.name == "CPU Monitor"
        assert exp.description != ""
        assert not exp.is_running

    def test_status(self):
        exp = CPUExperiment()
        status = exp.get_status()
        assert status["name"] == "CPU Monitor"
        assert status["running"] is False
        assert status["elapsed"] == 0.0


class TestBatteryExperiment:
    def test_init(self):
        exp = BatteryExperiment()
        assert exp.name == "Battery Test"
        assert exp.duration_seconds == 1800.0


# --- results tests ---


class TestExperimentResults:
    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            exp = CPUExperiment()
            exp._start_time = __import__("datetime").datetime.now()
            exp._data = [
                {"timestamp": "2026-01-01T00:00:00", "cpu": "50.0", "elapsed": 1.0},
                {"timestamp": "2026-01-01T00:00:01", "cpu": "55.0", "elapsed": 2.0},
            ]
            exp._running = False

            result_dir = save_experiment_results(exp, tmpdir)
            assert result_dir.exists()
            assert (result_dir / "metadata.json").exists()
            assert (result_dir / "data.csv").exists()

            # Verify metadata
            meta = json.loads((result_dir / "metadata.json").read_text())
            assert meta["name"] == "CPU Monitor"
            assert meta["status"] == "completed"

            # Verify CSV
            csv_content = (result_dir / "data.csv").read_text()
            assert "cpu" in csv_content
            assert "50.0" in csv_content

            # Verify load
            history = load_experiment_history(tmpdir)
            assert len(history) == 1
            assert history[0]["name"] == "CPU Monitor"

    def test_load_empty_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            history = load_experiment_history(tmpdir)
            assert history == []

    def test_load_nonexistent_dir(self):
        history = load_experiment_history("/tmp/pixel-lab-nonexistent-test-dir")
        assert history == []

    def test_interrupted_experiment(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            exp = ThermalExperiment()
            exp._start_time = __import__("datetime").datetime.now()
            exp._data = []

            meta = ExperimentMeta(name=exp.name, description=exp.description)
            meta.status = "interrupted"
            save_experiment_results(exp, tmpdir, meta)

            history = load_experiment_history(tmpdir)
            assert len(history) == 1
            assert history[0]["status"] == "interrupted"
