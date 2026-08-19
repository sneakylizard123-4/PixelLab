"""Monitor view — live metrics with sparkline graphs."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Label

from pixel_lab.graphs import progress_bar, sparkline


class MonitorView(Widget):
    """Live monitoring dashboard with progress bars and sparklines."""

    CSS = """
    .view-title {
        text-style: bold;
        color: cyan;
        text-align: center;
        height: 1;
    }
    .device-bar {
        height: 1;
        text-align: center;
    }
    .metric-row {
        height: auto;
    }
    .section-divider {
        height: 1;
        color: dark_green;
    }
    .graph-label {
        height: auto;
        color: dim;
    }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.device_label: Label | None = None
        self.cpu_bar: Label | None = None
        self.ram_bar: Label | None = None
        self.bat_bar: Label | None = None
        self.temp_label: Label | None = None
        self.net_rx_label: Label | None = None
        self.net_tx_label: Label | None = None
        self.storage_label: Label | None = None
        self.uptime_label: Label | None = None
        self.cpu_graph: Label | None = None
        self.ram_graph: Label | None = None
        self.temp_graph: Label | None = None

    def compose(self) -> ComposeResult:
        yield Label("[bold]LIVE MONITORING[/bold]", classes="view-title")
        self.device_label = Label("", classes="device-bar")
        yield self.device_label
        yield Label("\u2500" * 50, classes="section-divider")
        self.cpu_bar = Label("", classes="metric-row")
        self.ram_bar = Label("", classes="metric-row")
        self.bat_bar = Label("", classes="metric-row")
        self.temp_label = Label("", classes="metric-row")
        self.net_rx_label = Label("", classes="metric-row")
        self.net_tx_label = Label("", classes="metric-row")
        self.storage_label = Label("", classes="metric-row")
        self.uptime_label = Label("", classes="metric-row")
        yield self.cpu_bar
        yield self.ram_bar
        yield self.bat_bar
        yield self.temp_label
        yield Label("", classes="section-divider")
        yield self.net_rx_label
        yield self.net_tx_label
        yield Label("", classes="section-divider")
        yield self.storage_label
        yield self.uptime_label
        yield Label("\u2500" * 50, classes="section-divider")
        self.cpu_graph = Label("", classes="graph-label")
        self.ram_graph = Label("", classes="graph-label")
        self.temp_graph = Label("", classes="graph-label")
        yield self.cpu_graph
        yield self.ram_graph
        yield self.temp_graph

    def update_data(self, data: dict) -> None:
        if self.cpu_bar is None:
            return

        if not data.get("connected"):
            self.device_label.update("[red]\u25cf DISCONNECTED[/red] - Waiting for device...")
            self.cpu_bar.update("  CPU       --")
            self.ram_bar.update("  RAM       --")
            self.bat_bar.update("  Battery   --")
            self.temp_label.update("  Temp      --")
            self.net_rx_label.update("  RX        --")
            self.net_tx_label.update("  TX        --")
            self.storage_label.update("  Storage   --")
            self.uptime_label.update("  Uptime    --")
            self.cpu_graph.update("")
            self.ram_graph.update("")
            self.temp_graph.update("")
            return

        model = data.get("model", "Unknown")
        android = data.get("android", "?")
        adb_status = data.get("adb_status", "?")
        root = data.get("root", False)
        adb_color = "green" if adb_status == "ONLINE" else "red"
        root_color = "green" if root else "yellow"
        self.device_label.update(
            f"[bold]{model}[/bold]  Android {android}  "
            f"ADB [\u25cf {adb_status}]({adb_color})  "
            f"ROOT [\u25cf {'YES' if root else 'NO'}]({root_color})"
        )

        cpu = data.get("cpu", 0.0)
        ram_used = data.get("ram_used", 0.0)
        ram_total = data.get("ram_total", 0.0)
        ram_pct = (ram_used / ram_total * 100) if ram_total > 0 else 0.0
        bat = data.get("battery_pct", -1)
        bat_temp = data.get("battery_temp", -1.0)
        rx = data.get("network_rx_bytes", 0)
        tx = data.get("network_tx_bytes", 0)
        storage = data.get("storage", {})
        uptime = data.get("uptime", "Unknown")

        self.cpu_bar.update(f"  CPU       {progress_bar(cpu)}  {cpu:.1f}%")
        self.ram_bar.update(f"  RAM       {progress_bar(ram_pct)}  {ram_used:.1f}/{ram_total:.1f} GB")
        self.bat_bar.update(f"  Battery   {progress_bar(bat)}  {bat}%")
        self.temp_label.update(f"  Temp      {bat_temp:.1f}\u00b0C")
        self.net_rx_label.update(f"  RX        {rx / (1024*1024):.1f} MB")
        self.net_tx_label.update(f"  TX        {tx / (1024*1024):.1f} MB")
        self.storage_label.update(
            f"  Storage   {storage.get('used', 0):.1f} / {storage.get('total', 0):.1f} GB"
        )
        self.uptime_label.update(f"  Uptime    {uptime}")

        history = data.get("history")
        if history:
            self.cpu_graph.update(f"  CPU  {sparkline(history.cpu.values, width=50)}")
            self.ram_graph.update(f"  RAM  {sparkline(history.ram.values, width=50)}")
            self.temp_graph.update(f"  TEMP {sparkline(history.temperature.values, width=50)}")
