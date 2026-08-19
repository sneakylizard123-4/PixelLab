"""Textual TUI v0.2 — multi-view dashboard with views."""

from __future__ import annotations

import asyncio
import logging
import shutil

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.reactive import reactive
from textual.timer import Timer
from textual.widget import Widget
from textual.widgets import Footer, Header, Label

from pixel_lab.adb import DeviceStatus
from pixel_lab.client import ADBClient
from pixel_lab.config import Config
from pixel_lab.history import MetricsStore
from pixel_lab.logcat import launch_logcat
from pixel_lab.screenshot import capture_screenshot
from pixel_lab.scrcpy import start_scrcpy
from pixel_lab.views.experiments import ExperimentsView
from pixel_lab.views.info import InfoView
from pixel_lab.views.monitor import MonitorView
from pixel_lab.views.network import NetworkView
from pixel_lab.views.processes import ProcessesView
from pixel_lab.views.thermal import ThermalView

log = logging.getLogger(__name__)

VIEW_CLASSES = {
    "monitor": MonitorView,
    "info": InfoView,
    "processes": ProcessesView,
    "thermal": ThermalView,
    "network": NetworkView,
    "experiments": ExperimentsView,
}


class PixelLabApp(App):
    """Pixel Lab v0.2 — Terminal dashboard for a rooted Pixel 3."""

    CSS = """
    Screen {
        layout: vertical;
    }
    #main {
        height: 1fr;
        padding: 0 1;
    }
    #view-container {
        height: 1fr;
    }
    .status-online { color: green; }
    .status-offline { color: red; }
    .status-unauthorized { color: yellow; }
    #action-bar {
        dock: bottom;
        height: auto;
        text-align: center;
        border-top: solid green;
    }
    #status-message {
        dock: bottom;
        height: auto;
        text-align: center;
        color: yellow;
        display: none;
    }
    #title {
        text-align: center;
        text-style: bold;
        color: cyan;
        height: auto;
    }
    """

    BINDINGS = [
        Binding("1", "view_monitor", "Monitor"),
        Binding("2", "view_info", "Info"),
        Binding("3", "view_processes", "Processes"),
        Binding("4", "view_thermal", "Thermal"),
        Binding("5", "view_network", "Network"),
        Binding("6", "view_experiments", "Experiments"),
        Binding("s", "screenshot", "Screenshot"),
        Binding("v", "scrcpy", "scrcpy"),
        Binding("l", "logcat", "Logcat"),
        Binding("t", "terminal", "Terminal"),
        Binding("r", "reboot", "Reboot"),
        Binding("q", "quit", "Quit"),
    ]

    TITLE = "Pixel Lab v0.2"

    device_status = reactive(DeviceStatus.NO_DEVICE)
    status_message = reactive("")

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.config = Config.load()
        self.config.ensure_dirs()
        self.client = ADBClient()
        self.metrics = MetricsStore(max_duration=self.config.history_duration)
        self._refresh_timer: Timer | None = None
        self._current_view = "monitor"
        self._active_widget: Widget | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="main"):
            yield Label("[bold cyan]PIXEL LAB[/]  [dim]v0.2[/]", id="title")
            with Vertical(id="view-container"):
                yield MonitorView(id="view-monitor")
        yield Label(self.status_message, id="status-message")
        yield Label(
            "[1] Monitor  [2] Info  [3] Processes  [4] Thermal  "
            "[5] Network  [6] Experiments\n"
            "[S] Screenshot  [V] scrcpy  [L] Logcat  [R] Reboot  [Q] Quit",
            id="action-bar",
        )
        yield Footer()

    async def on_mount(self) -> None:
        self._refresh_timer = self.set_interval(
            self.config.refresh_interval, self.refresh_dashboard
        )

    async def refresh_dashboard(self) -> None:
        try:
            status, serial = await self.client.is_connected()
            self.device_status = status

            if status == DeviceStatus.ONLINE and serial:
                self._hide_status()

                cpu_task = self.client.get_cpu_percent()
                mem_task = self.client.get_memory()
                bat_task = self.client.get_battery()
                net_task = self.client.get_network_stats()
                uptime_task = self.client.get_uptime()

                cpu, (ram_used, ram_total), battery, net_stats, uptime = (
                    await asyncio.gather(
                        cpu_task, mem_task, bat_task, net_task, uptime_task
                    )
                )

                total_rx = sum(ns.rx_bytes for ns in net_stats)
                total_tx = sum(ns.tx_bytes for ns in net_stats)
                ram_pct = (ram_used / ram_total * 100) if ram_total > 0 else 0.0

                self.metrics.update(
                    cpu=cpu,
                    ram=ram_pct,
                    battery=battery.percentage if battery.is_valid else 0.0,
                    temperature=battery.temperature_c if battery.temperature_c > 0 else 0.0,
                    network_rx=total_rx,
                    network_tx=total_tx,
                )

                data = {
                    "connected": True,
                    "model": await self.client.get_model(),
                    "android": await self.client.get_android_version(),
                    "adb_status": "ONLINE",
                    "root": await self.client.check_root(),
                    "cpu": cpu,
                    "ram_used": ram_used,
                    "ram_total": ram_total,
                    "battery_pct": battery.percentage if battery.is_valid else -1,
                    "battery_temp": battery.temperature_c,
                    "battery_status": battery.status_text,
                    "network_rx_bytes": total_rx,
                    "network_tx_bytes": total_tx,
                    "uptime": uptime,
                    "history": self.metrics,
                    "network_ifaces": [
                        {
                            "interface": ns.interface,
                            "ip": ns.ip_address,
                            "state": ns.state,
                            "rx": ns.rx_bytes,
                            "tx": ns.tx_bytes,
                        }
                        for ns in net_stats
                    ],
                }

                self._update_current_view(data)

            elif status == DeviceStatus.UNAUTHORIZED:
                self._show_status("Unlock the Pixel and accept\nthe USB debugging prompt.")
                self._update_current_view({"connected": False})
            else:
                self._show_status("No Pixel detected.\nConnect the phone via USB.")
                self._update_current_view({"connected": False})

        except Exception as exc:
            log.error("Refresh error: %s", exc, exc_info=True)
            self._show_status(f"Error: {exc}")

    def _update_current_view(self, data: dict) -> None:
        try:
            view_id = f"view-{self._current_view}"
            container = self.query_one("#view-container")
            matches = container.query(f"#{view_id}")
            if not matches:
                return
            widget = matches.first()
            if widget is None:
                return
            if hasattr(widget, "update_data"):
                if self._current_view == "info":
                    self._update_info_data_sync(data, widget)
                elif self._current_view == "processes":
                    self._update_processes_data_sync(data, widget)
                elif self._current_view == "thermal":
                    self._update_thermal_data_sync(data, widget)
                else:
                    widget.update_data(data)
        except Exception as exc:
            log.error("View update error: %s", exc)

    def _update_info_data_sync(self, data: dict, widget: InfoView) -> None:
        if not data.get("connected"):
            widget.update_data(data)
            return
        asyncio.create_task(self._populate_info(data, widget))

    async def _populate_info(self, data: dict, widget: InfoView) -> None:
        hardware = {
            "Model": await self.client.get_model(),
            "Manufacturer": await self.client.get_manufacturer(),
            "Codename": await self.client.get_codename(),
            "SoC": await self.client.get_soc(),
            "CPU Arch": await self.client.get_cpu_arch(),
            "CPU Cores": await self.client.get_cpu_cores(),
        }
        android_info = {
            "Android": await self.client.get_android_version(),
            "SDK": await self.client.get_sdk_version(),
            "Build ID": await self.client.get_build_id(),
            "Fingerprint": (await self.client.get_fingerprint())[:60],
            "Kernel": (await self.client.get_kernel_version())[:40],
            "Security Patch": await self.client.get_security_patch(),
        }
        boot = {
            "Bootloader": await self.client.get_bootloader(),
            "Root": "YES" if await self.client.check_root() else "NO",
        }
        display = await self.client.get_display_info()
        storage = await self.client.get_storage()
        widget.update_data({
            **data,
            "hardware": hardware,
            "android_info": android_info,
            "boot": boot,
            "display": display,
            "storage": {
                "total_gb": storage.total_gb,
                "used_gb": storage.used_gb,
                "free_gb": storage.free_gb,
            },
        })

    def _update_processes_data_sync(self, data: dict, widget: ProcessesView) -> None:
        if not data.get("connected"):
            widget.update_data(data)
            return
        asyncio.create_task(self._populate_processes(data, widget))

    async def _populate_processes(self, data: dict, widget: ProcessesView) -> None:
        procs = await self.client.get_processes()
        widget.update_data({
            **data,
            "processes": [
                {"pid": p.pid, "name": p.name, "cpu": p.cpu_percent, "ram": p.ram_kb}
                for p in procs
            ],
        })

    def _update_thermal_data_sync(self, data: dict, widget: ThermalView) -> None:
        if not data.get("connected"):
            widget.update_data(data)
            return
        asyncio.create_task(self._populate_thermal(data, widget))

    async def _populate_thermal(self, data: dict, widget: ThermalView) -> None:
        zones = await self.client.get_thermal_zones()
        widget.update_data({
            **data,
            "thermal_zones": [
                {"name": z.name, "type": z.zone_type, "temp": z.temperature_c}
                for z in zones
            ],
        })

    def _show_status(self, msg: str) -> None:
        self.status_message = msg
        w = self.query_one("#status-message")
        w.update(msg)
        w.display = True

    def _hide_status(self) -> None:
        self.status_message = ""
        w = self.query_one("#status-message")
        w.display = False

    # --- View switching ---

    def _switch_view(self, name: str) -> None:
        if name == self._current_view:
            return

        container = self.query_one("#view-container")
        container.remove_children()

        view_cls = VIEW_CLASSES.get(name)
        if view_cls:
            view = view_cls(id=f"view-{name}")
            container.mount(view)
            self._current_view = name

    def action_view_monitor(self) -> None:
        self._switch_view("monitor")

    def action_view_info(self) -> None:
        self._switch_view("info")

    def action_view_processes(self) -> None:
        self._switch_view("processes")

    def action_view_thermal(self) -> None:
        self._switch_view("thermal")

    def action_view_network(self) -> None:
        self._switch_view("network")

    def action_view_experiments(self) -> None:
        self._switch_view("experiments")

    # --- Actions ---

    async def action_screenshot(self) -> None:
        if not self.client.serial:
            self._show_status("No device connected.")
            return
        result = await capture_screenshot(self.client.serial)
        self._show_status(result)
        self.set_timer(3.0, self._hide_status)

    async def action_scrcpy(self) -> None:
        if not self.client.serial:
            self._show_status("No device connected.")
            return
        success, msg = await start_scrcpy(self.client.serial)
        self._show_status(msg)
        self.set_timer(3.0, self._hide_status)

    async def action_logcat(self) -> None:
        if not self.client.serial:
            self._show_status("No device connected.")
            return
        success, msg = await launch_logcat(self.client.serial)
        self._show_status(msg)
        self.set_timer(3.0, self._hide_status)

    async def action_terminal(self) -> None:
        term = None
        for name in ["xterm", "xfce4-terminal", "gnome-terminal", "konsole", "alacritty", "kitty"]:
            if shutil.which(name):
                term = name
                break
        if not term:
            self._show_status("No terminal found. Run: adb shell")
            return
        adb_cmd = ["adb"]
        if self.client.serial:
            adb_cmd += ["-s", self.client.serial]
        adb_cmd += ["shell"]
        try:
            await asyncio.create_subprocess_exec(
                term, *adb_cmd,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
        except Exception as exc:
            self._show_status(f"Failed: {exc}")

    _awaiting_reboot_confirm = False

    async def action_reboot(self) -> None:
        if not self.client.serial:
            self._show_status("No device connected.")
            return
        model = await self.client.get_model()
        self._show_status(
            f"Reboot {model}?\nPress [Y] Yes  [N] Cancel"
        )
        self._awaiting_reboot_confirm = True

    async def confirm_reboot(self) -> None:
        self._awaiting_reboot_confirm = False
        self._show_status("Rebooting...")
        await self.client.reboot()
        self.client.set_serial(None)
        self.device_status = DeviceStatus.NO_DEVICE
        self._show_status("Reboot sent. Waiting for device...")

    async def cancel_reboot(self) -> None:
        self._awaiting_reboot_confirm = False
        self._hide_status()

    async def on_key(self, event) -> None:
        if self._awaiting_reboot_confirm:
            if event.character in ("y", "Y"):
                await self.confirm_reboot()
                event.prevent_default()
            elif event.character in ("n", "N"):
                await self.cancel_reboot()
                event.prevent_default()
