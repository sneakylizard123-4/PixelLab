"""Storage Test experiment — basic read/write benchmark."""

from __future__ import annotations

import asyncio
import time

from pixel_lab.experiments import Experiment


class StorageExperiment(Experiment):
    name = "Storage Test"
    description = "Basic read/write benchmark. Writes temp file then deletes it."
    duration_seconds = 60.0
    collect_interval = 5.0

    def __init__(self, config=None, **kwargs) -> None:
        super().__init__(config=config, **kwargs)
        cfg = config or {}
        self.test_size_mb: int = cfg.get("test_size_mb", 10)

    async def setup(self, client) -> None:
        pass

    async def collect(self, client) -> dict[str, str]:
        test_file = "/data/local/tmp/pixellab_bench.tmp"
        size_bytes = self.test_size_mb * 1024 * 1024

        # Write test
        write_cmd = (
            f"dd if=/dev/zero of={test_file} bs=1048576 "
            f"count={self.test_size_mb} 2>&1"
        )
        t0 = time.monotonic()
        rc, out, _ = await client.shell_cmd("sh", "-c", write_cmd, timeout=30.0)
        write_time = time.monotonic() - t0

        write_speed = 0.0
        if rc == 0 and write_time > 0:
            write_speed = round(size_bytes / write_time / (1024 * 1024), 1)

        # Read test
        read_cmd = f"dd if={test_file} of=/dev/null bs=1048576 2>&1"
        t0 = time.monotonic()
        rc, out, _ = await client.shell_cmd("sh", "-c", read_cmd, timeout=30.0)
        read_time = time.monotonic() - t0

        read_speed = 0.0
        if rc == 0 and read_time > 0:
            read_speed = round(size_bytes / read_time / (1024 * 1024), 1)

        # Cleanup
        await client.shell_cmd("rm", "-f", test_file)

        return {
            "write_speed_mbps": str(write_speed),
            "read_speed_mbps": str(read_speed),
            "test_size_mb": str(self.test_size_mb),
        }
