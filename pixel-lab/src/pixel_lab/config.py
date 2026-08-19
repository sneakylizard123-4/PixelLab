"""Configuration — local config file with sensible defaults."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from pathlib import Path

log = logging.getLogger(__name__)

CONFIG_DIR = Path.home() / ".config" / "pixel-lab"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULTS = {
    "refresh_interval": 1.0,
    "history_duration": 300,
    "screenshot_dir": str(Path.home() / "pixel-lab-screenshots"),
    "experiment_dir": str(Path.home() / "pixel-lab-experiments"),
    "log_level": "INFO",
}


@dataclass
class Config:
    refresh_interval: float = 1.0
    history_duration: int = 300
    screenshot_dir: str = ""
    experiment_dir: str = ""
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        if not self.screenshot_dir:
            self.screenshot_dir = str(Path.home() / "pixel-lab-screenshots")
        if not self.experiment_dir:
            self.experiment_dir = str(Path.home() / "pixel-lab-experiments")

    @classmethod
    def load(cls) -> "Config":
        if CONFIG_FILE.exists():
            try:
                data = json.loads(CONFIG_FILE.read_text())
                return cls(**{k: v for k, v in data.items() if k in DEFAULTS})
            except Exception as exc:
                log.warning("Failed to load config: %s", exc)
        return cls()

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(asdict(self), indent=2))

    def ensure_dirs(self) -> None:
        Path(self.screenshot_dir).mkdir(parents=True, exist_ok=True)
        Path(self.experiment_dir).mkdir(parents=True, exist_ok=True)
