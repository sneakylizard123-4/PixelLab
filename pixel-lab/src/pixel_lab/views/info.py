"""Info view — detailed device information."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Label


class InfoView(Widget):
    """Detailed device information display."""

    CSS = """
    .view-title { text-style: bold; color: cyan; text-align: center; height: 1; }
    .kv { height: auto; }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.content: Label | None = None

    def compose(self) -> ComposeResult:
        yield Label("[bold]DEVICE INFORMATION[/bold]", classes="view-title")
        self.content = Label("Loading...", classes="kv")
        yield self.content

    def update_data(self, data: dict) -> None:
        if self.content is None:
            return

        if not data.get("connected"):
            self.content.update("[red]Device not connected.[/red]")
            return

        lines = []
        lines.append("[bold green]HARDWARE[/bold green]")
        for k, v in data.get("hardware", {}).items():
            lines.append(f"  {k:<18}{v}")
        lines.append("")
        lines.append("[bold green]ANDROID[/bold green]")
        for k, v in data.get("android_info", {}).items():
            lines.append(f"  {k:<18}{v}")
        lines.append("")
        lines.append("[bold green]BOOT[/bold green]")
        for k, v in data.get("boot", {}).items():
            lines.append(f"  {k:<18}{v}")
        lines.append("")
        lines.append("[bold green]DISPLAY[/bold green]")
        for k, v in data.get("display", {}).items():
            lines.append(f"  {k:<18}{v}")
        lines.append("")
        lines.append("[bold green]STORAGE[/bold green]")
        storage = data.get("storage", {})
        if storage:
            lines.append(f"  {'Total':<18}{storage.get('total_gb', 0):.1f} GB")
            lines.append(f"  {'Used':<18}{storage.get('used_gb', 0):.1f} GB")
            lines.append(f"  {'Free':<18}{storage.get('free_gb', 0):.1f} GB")
        lines.append("")
        lines.append("[bold green]NETWORK[/bold green]")
        for iface in data.get("network_ifaces", []):
            lines.append(f"  Interface: {iface.get('interface', '?')}")
            lines.append(f"  IP:        {iface.get('ip', 'N/A')}")
            lines.append(f"  State:     {iface.get('state', '?')}")
            lines.append("")

        self.content.update("\n".join(lines))
