"""Network view — network interface monitoring."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import DataTable, Label

from pixel_lab.graphs import format_bytes, sparkline


class NetworkView(Widget):
    """Network monitoring view."""

    CSS = """
    .view-title { text-style: bold; color: cyan; text-align: center; height: 1; }
    #net-table { height: auto; }
    .net-graph { height: auto; color: dim; }
    .footer-hint { height: 1; color: dim; text-align: center; }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.table: DataTable | None = None
        self.rx_graph: Label | None = None
        self.tx_graph: Label | None = None

    def compose(self) -> ComposeResult:
        yield Label("[bold]NETWORK[/bold]", classes="view-title")
        self.table = DataTable(id="net-table")
        self.table.add_columns("INTERFACE", "IP", "STATE", "RX", "TX")
        yield self.table
        self.rx_graph = Label("", classes="net-graph")
        self.tx_graph = Label("", classes="net-graph")
        yield self.rx_graph
        yield self.tx_graph
        yield Label("[Q] Back", classes="footer-hint")

    def update_data(self, data: dict) -> None:
        if self.table is None:
            return

        ifaces = data.get("network_ifaces", [])
        self.table.clear()
        for ns in ifaces:
            self.table.add_row(
                ns.get("interface", "?"),
                ns.get("ip", "N/A"),
                ns.get("state", "?"),
                format_bytes(ns.get("rx", 0)),
                format_bytes(ns.get("tx", 0)),
            )

        history = data.get("history")
        if history:
            self.rx_graph.update(f"  RX {sparkline(history.network_rx.values, width=50)}")
            self.tx_graph.update(f"  TX {sparkline(history.network_tx.values, width=50)}")
