"""Experiments view — experiment browser, runner, and history."""

from __future__ import annotations

import asyncio

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Label

from pixel_lab.experiments import (
    Experiment,
    ExperimentMeta,
    load_experiment_history,
    save_experiment_results,
)
from pixel_lab.experiments.cpu_monitor import CPUExperiment
from pixel_lab.experiments.thermal_monitor import ThermalExperiment
from pixel_lab.experiments.battery_test import BatteryExperiment
from pixel_lab.experiments.storage_test import StorageExperiment
from pixel_lab.experiments.network_monitor import NetworkExperiment
from pixel_lab.experiments.screen_test import ScreenExperiment


EXPERIMENT_REGISTRY: list[type[Experiment]] = [
    CPUExperiment,
    ThermalExperiment,
    BatteryExperiment,
    StorageExperiment,
    NetworkExperiment,
    ScreenExperiment,
]


class ExperimentsView(Widget):
    """Experiment browser and runner."""

    CSS = """
    .view-title { text-style: bold; color: cyan; text-align: center; height: 1; }
    .exp-list { height: auto; }
    .exp-detail { height: auto; }
    .exp-status { height: auto; color: yellow; }
    .footer-hint { height: 1; color: dim; text-align: center; }
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._selected = 0
        self._running_exp: Experiment | None = None
        self._run_task: asyncio.Task | None = None

    def compose(self) -> ComposeResult:
        yield Label("[bold]EXPERIMENTS[/bold]", classes="view-title")
        self.list_label = Label("", classes="exp-list")
        yield self.list_label
        self.detail_label = Label("", classes="exp-detail")
        yield self.detail_label
        self.status_label = Label("", classes="exp-status")
        yield self.status_label
        self.history_label = Label("", classes="exp-detail")
        yield self.history_label
        yield Label(
            "[\u2191/\u2193] Select  [Enter] Start/Stop  [Q] Back",
            classes="footer-hint",
        )

    def _refresh_list(self) -> None:
        lines = []
        for i, exp_cls in enumerate(EXPERIMENT_REGISTRY):
            marker = ">" if i == self._selected else " "
            lines.append(f"  {marker} {exp_cls.name}")
        self.list_label.update("\n".join(lines))

        if 0 <= self._selected < len(EXPERIMENT_REGISTRY):
            exp_cls = EXPERIMENT_REGISTRY[self._selected]
            self.detail_label.update(
                f"\n  [bold]{exp_cls.name}[/bold]\n"
                f"  {exp_cls.description}\n"
                f"  Duration: {exp_cls.duration_seconds:.0f}s"
            )

    def on_mount(self) -> None:
        self._refresh_list()
        self._load_history()

    def _load_history(self) -> None:
        app = self.app
        if not hasattr(app, "config"):
            return
        history = load_experiment_history(app.config.experiment_dir)
        if history:
            lines = ["[bold green]RECENT HISTORY[/bold green]"]
            for h in history[:5]:
                lines.append(
                    f"  {h.get('start_time', '?')[:16]}  "
                    f"{h.get('name', '?'):<18} "
                    f"{h.get('duration_seconds', 0):.0f}s  "
                    f"{h.get('status', '?')}"
                )
            self.history_label.update("\n".join(lines))
        else:
            self.history_label.update("  No experiment history yet.")

    def on_key(self, event) -> None:
        if event.key == "up":
            self._selected = max(0, self._selected - 1)
            self._refresh_list()
            event.prevent_default()
        elif event.key == "down":
            self._selected = min(len(EXPERIMENT_REGISTRY) - 1, self._selected + 1)
            self._refresh_list()
            event.prevent_default()
        elif event.key == "enter":
            self._toggle_experiment()
            event.prevent_default()

    def _toggle_experiment(self) -> None:
        app = self.app
        if self._running_exp:
            if self._run_task and not self._run_task.done():
                self._run_task.cancel()
            if app.client:
                asyncio.create_task(self._finish_experiment())
            self.status_label.update("[red]Stopping...[/red]")
        else:
            if 0 <= self._selected < len(EXPERIMENT_REGISTRY):
                exp_cls = EXPERIMENT_REGISTRY[self._selected]
                self._running_exp = exp_cls()
                self._run_task = asyncio.create_task(self._run_experiment())

    async def _run_experiment(self) -> None:
        app = self.app
        exp = self._running_exp
        if not exp or not app.client:
            return
        try:
            self.status_label.update(f"[yellow]Running: {exp.name}...[/yellow]")
            await exp.start(app.client)
            await exp.run_loop(app.client)
            await exp.stop(app.client)
            save_experiment_results(exp, app.config.experiment_dir)
            self.status_label.update(f"[green]Completed: {exp.name}[/green]")
            self._load_history()
        except asyncio.CancelledError:
            if exp and app.client:
                await exp.stop(app.client)
                meta = ExperimentMeta(
                    name=exp.name,
                    description=exp.description,
                )
                meta.status = "interrupted"
                save_experiment_results(exp, app.config.experiment_dir, meta)
            self.status_label.update("[yellow]Interrupted[/yellow]")
        except Exception as exc:
            self.status_label.update(f"[red]Error: {exc}[/red]")
        finally:
            self._running_exp = None

    async def _finish_experiment(self) -> None:
        exp = self._running_exp
        app = self.app
        if exp and app.client:
            await exp.stop(app.client)

    def get_live_status(self) -> dict | None:
        if self._running_exp:
            return self._running_exp.get_status()
        return None
