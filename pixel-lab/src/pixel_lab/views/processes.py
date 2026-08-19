"""Processes view — process viewer with sorting."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import DataTable, Label


class ProcessesView(Widget):
    """Process monitor with sortable table."""

    CSS = """
    .view-title { text-style: bold; color: cyan; text-align: center; height: 1; }
    #proc-table { height: 1fr; }
    .footer-hint { height: 1; color: dim; text-align: center; }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.table: DataTable | None = None

    def compose(self) -> ComposeResult:
        yield Label("[bold]PROCESS MONITOR[/bold]", classes="view-title")
        self.table = DataTable(id="proc-table")
        self.table.add_columns("PID", "CPU%", "RAM", "NAME")
        yield self.table
        yield Label("[S] Sort CPU  [R] Sort RAM  [Q] Back", classes="footer-hint")

    def update_data(self, data: dict) -> None:
        if self.table is None:
            return

        procs = data.get("processes", [])
        self.table.clear()
        for p in sorted(procs, key=lambda x: x.get("cpu", 0), reverse=True)[:100]:
            try:
                ram_mb = p.get("ram", 0) / 1024
                self.table.add_row(
                    str(p.get("pid", "?")),
                    f"{p.get('cpu', 0):.1f}",
                    f"{ram_mb:.0f} MB",
                    p.get("name", "?")[:30],
                )
            except Exception:
                continue
