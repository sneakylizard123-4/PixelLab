"""Entry point — run the Pixel Lab TUI."""

from __future__ import annotations

import logging

from pixel_lab.ui import PixelLabApp


def setup_logging() -> None:
    from pathlib import Path

    log_dir = Path(__file__).resolve().parent.parent.parent / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "pixel-lab.log"

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file),
        ],
    )


def main() -> None:
    setup_logging()
    app = PixelLabApp()
    app.run()


if __name__ == "__main__":
    main()
