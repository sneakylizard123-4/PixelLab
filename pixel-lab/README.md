# Pixel Lab v0.1

A local Linux terminal dashboard for monitoring and controlling a rooted Google Pixel 3 connected over ADB.

## Requirements

- Python 3.10+
- [ADB / Android SDK Platform Tools](https://developer.android.com/tools/adb) in your PATH
- [scrcpy](https://github.com/Genymobile/scrcpy) (optional, for screen mirroring)
- A rooted Google Pixel 3 connected via USB

## Installation

```bash
cd pixel-lab
pip install -e .
```

For development:

```bash
pip install -e ".[dev]"
```

## Usage

```bash
pixel-lab
```

Or run directly:

```bash
python -m pixel_lab.main
```

### Keyboard Controls

| Key | Action |
|-----|--------|
| S | Capture screenshot |
| V | Start scrcpy |
| L | Open logcat in terminal |
| T | Open ADB shell in terminal |
| R | Reboot device (requires confirmation) |
| Q | Quit |

## Features

- **Real-time dashboard** — refreshes every second
- **Device info** — model, Android version, root status
- **Battery monitoring** — percentage, charging status, temperature
- **System monitoring** — CPU utilization, RAM usage, uptime
- **Screenshots** — saved to `screenshots/` on the host
- **scrcpy integration** — launch screen mirroring
- **Logcat viewer** — opens in a separate terminal
- **ADB shell** — opens in a separate terminal
- **Graceful disconnect handling** — no crash if the phone is unplugged
- **Reconnect detection** — automatically resumes monitoring

## Project Structure

```
pixel-lab/
├── pyproject.toml
├── README.md
├── src/pixel_lab/
│   ├── __init__.py
│   ├── main.py        — entry point
│   ├── adb.py         — ADB wrapper
│   ├── device.py      — device identity
│   ├── battery.py     — battery monitoring
│   ├── system.py      — CPU, RAM, uptime
│   ├── screenshot.py  — screenshot capture
│   ├── scrcpy.py      — scrcpy integration
│   ├── logcat.py      — logcat launcher
│   └── ui.py          — Textual TUI dashboard
├── screenshots/
├── logs/
└── tests/
    └── test_parsing.py
```

## Running Tests

```bash
pytest
```

## Logs

Application logs are written to `logs/pixel-lab.log`.
