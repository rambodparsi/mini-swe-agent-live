"""Terminal progress: a live panel on a terminal, one line per finished task otherwise (e.g. in a log file)."""
import sys
import threading
import time
from collections import Counter

from rich.console import Console, Group
from rich.live import Live
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn, TimeRemainingColumn
from rich.table import Table

COLORS = {"resolved": "green", "empty_patch": "dim", "error": "red", "patch_corrupt": "magenta"}


class Display:
    def __init__(self, title: str, total: int, workers: int):
        self.console = Console()
        self.live_mode = sys.stdout.isatty()
        self.lock = threading.Lock()
        self.active: dict[int, tuple[str, str, str, float]] = {}
        self.reasons: Counter = Counter()
        self.cached = self.done = 0
        self.total, self.workers, self.title = total, workers, title
        self.progress = Progress(TextColumn("[bold]{task.description}"), BarColumn(), MofNCompleteColumn(),
                                 TextColumn("{task.percentage:>3.0f}%"), TimeElapsedColumn(), TextColumn("ETA"),
                                 TimeRemainingColumn())
        self.bar = self.progress.add_task(title, total=total)
        self.live = Live(self.render(), console=self.console, refresh_per_second=2) if self.live_mode else None

    def render(self):
        counts = " · ".join(f"[{COLORS.get(k, 'yellow')}]{k} {v}[/]" for k, v in self.reasons.most_common())
        table = Table(expand=True, show_edge=False, header_style="bold")
        for col in ("worker", "submission", "task", "phase", "elapsed"):
            table.add_column(col)
        for w, (sub, task, phase, start) in sorted(self.active.items()):
            table.add_row(str(w), sub, task, phase, time.strftime("%H:%M:%S", time.gmtime(time.time() - start)))
        return Group(self.progress, f" {counts or 'waiting for the first result'}  [dim]· cached {self.cached}[/]",
                     table)

    def __enter__(self):
        if self.live:
            self.live.start()
            threading.Thread(target=self._tick, daemon=True).start()
        else:
            self.console.print(f"{self.title}: {self.total} jobs, {self.workers} workers")
        return self

    def _tick(self):
        while self.live and self.live.is_started:
            with self.lock:
                self.live.update(self.render())
            time.sleep(0.5)

    def __exit__(self, *exc):
        if self.live:
            with self.lock:
                self.live.update(self.render())
            self.live.stop()

    def phase(self, worker: int, submission: str, task: str):
        start = time.time()

        def set_phase(name: str):
            with self.lock:
                self.active[worker] = (submission, task, name, start)
        return set_phase

    def finished(self, worker: int, record: dict):
        with self.lock:
            self.active.pop(worker, None)
            self.reasons[record["reason"]] += 1
            self.cached += record["cached"]
            self.done += 1
            self.progress.advance(self.bar)
            if not self.live:
                self.console.print(f"[{self.done}/{self.total}] {record['submission']} {record['instance_id']}: "
                                   f"{record['reason']}" + (" (cached)" if record["cached"] else ""))
