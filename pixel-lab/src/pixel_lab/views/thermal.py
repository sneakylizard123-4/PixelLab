"""Thermal view — thermal zone display."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import DataTable, Label


class ThermalView(Widget):
    """Thermal zone monitoring view."""

    CSS = """
    .view-title { text-style: bold; color: cyan; text-align: center; height: 1; }
    #thermal-table { height: 1fr; }
    .footer-hint { height: 1; color: dim; text-align: center; }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.table: DataTable | None = None

    def compose(self) -> ComposeResult:
        yield Label("[bold]THERMAL MONITOR[/bold]", classes="view-title")
        self.table = DataTable(id="thermal-table")
        self.table.add_columns("ZONE", "TYPE", "TEMP")
        yield self.table
        yield Label("[Q] Back", classes="footer-hint")

    def update_data(self, data: dict) -> None:
        if self.table is None:
            return

        zones = data.get("thermal_zones", [])
        self.table.clear()
        for tz in sorted(zones, key=lambda z: z.get("type", z.get("name", ""))):
            temp = tz.get("temp", -1)
            temp_str = f"{temp:.1f}\u00b0C" if temp > 0 else "N/A"
            self.table.add_row(
                tz.get("name", "?"),
                tz.get("type", "?"),
                temp_str,
            )
