"""Progress of stages 3-5, adapted from swe-patch-evaluator's display: on a terminal a live panel (progress bar, result
counts, one row per running job); otherwise, e.g. in a log file, one line per finished job. `run_jobs` runs the jobs
in parallel: a job that raises is counted as an error and written to errors_stage<N>.txt of the run, and the other jobs
go on; every finished job gets its row in the run's timing.csv; Ctrl-C removes the containers this process started."""

import queue
import sys
import threading
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable

from rich.console import Console, Group
from rich.live import Live
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn, TimeRemainingColumn
from rich.table import Table

COLORS = {"error": "red", "passed": "green", "failed": "yellow", "tests": "green", "no_difference": "cyan",
          "unfinished": "magenta", "valid difference": "green", "flagged difference only": "yellow",
          "no difference": "cyan"}  # fmt: skip


class Display:
    def __init__(self, title: str, total: int, workers: int, skipped: int):
        self.console, self.live_mode, self.lock = Console(), sys.stdout.isatty(), threading.Lock()
        self.active: dict[int, tuple[str, str, float]] = {}
        self.results, self.done = Counter(), 0
        self.title, self.total, self.workers, self.skipped = title, total, workers, skipped
        self.progress = Progress(TextColumn("[bold]{task.description}"), BarColumn(), MofNCompleteColumn(),
                                 TextColumn("{task.percentage:>3.0f}%"), TimeElapsedColumn(), TextColumn("ETA"),
                                 TimeRemainingColumn())  # fmt: skip
        self.bar = self.progress.add_task(title, total=total)
        self.live = Live(self.render(), console=self.console, refresh_per_second=2) if self.live_mode else None

    def render(self):
        counts = " · ".join(f"[{COLORS.get(k, 'white')}]{k} {v}[/]" for k, v in sorted(self.results.items()))
        table = Table(expand=True, show_edge=False, header_style="bold")
        for col in ("worker", "task", "job", "elapsed"):
            table.add_column(col)
        for w, (task, job, start) in sorted(self.active.items()):
            table.add_row(str(w), task, job, time.strftime("%H:%M:%S", time.gmtime(time.time() - start)))
        status = f" {counts or 'waiting for the first result'}  [dim]· {self.skipped} already done, skipped[/]"
        return Group(self.progress, status, table)

    def __enter__(self):
        self.console.print(f"{self.title}: {self.total} jobs, {self.workers} workers, {self.skipped} already done")
        if self.live:
            self.live.start()
            threading.Thread(target=self._tick, daemon=True).start()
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
        self.console.print(f"{self.title}: " + (", ".join(f"{k} {v}" for k, v in sorted(self.results.items())) or "nothing to do"))  # fmt: skip

    def start(self, worker: int, task: str, job: str) -> None:
        with self.lock:
            self.active[worker] = (task, job, time.time())

    def finished(self, worker: int, task: str, job: str, result: str) -> None:
        with self.lock:
            start = self.active.pop(worker, (task, job, time.time()))[2]
            self.results[result] += 1
            self.done += 1
            self.progress.advance(self.bar)
            if not self.live:
                minutes = (time.time() - start) / 60
                self.console.print(f"[{self.done}/{self.total}] {task} {job}: {result} ({minutes:.1f} min)")


def interleave(jobs: list[tuple]) -> list[tuple]:
    """Jobs ordered round-robin by task, so that the jobs of one task do not all run at once: several containers of the
    same large suite slow each other down far more than other work does."""
    by_task = {}
    for job in jobs:
        by_task.setdefault(job[0], []).append(job)
    rounds = max(map(len, by_task.values()), default=0)
    return [group[i] for i in range(rounds) for group in by_task.values() if i < len(group)]


def run_jobs(cfg, stage: str, jobs: list[tuple[str, str, Callable]], workers: int, skipped: int) -> dict:
    """jobs: (task, item, function returning a result label, or a label and extra columns of timing.csv), started
    round-robin by task with at most cfg.max_jobs_per_task of one task running at once. Returns the counts that
    run.json records."""
    from patchdifftest.box import remove_running
    from patchdifftest.runs import now, record_job

    title, errors = f"stage {stage}", cfg.out(f"errors_stage{stage}.txt")
    free = queue.Queue()
    for w in range(1, workers + 1):
        free.put(w)
    log = []

    def work(task, name, fn, display):
        w, start, begun, extra = free.get(), time.time(), now(), {}
        display.start(w, task, name)
        try:
            result = fn()
            if isinstance(result, tuple):
                result, extra = result
        except Exception as e:  # one failing job must not stop a run of hours; the error is logged
            result = "error"
            log.append(f"## {task} {name}\n{type(e).__name__}: {e}\n{traceback.format_exc()}\n")
        finally:
            free.put(w)
        record_job(cfg, dict(stage=stage, instance_id=task, item=name, start=begun, end=now(),
                             seconds=round(time.time() - start), status=result, **extra))  # fmt: skip
        display.finished(w, task, name, result)

    pending, running, cond, cap = interleave(jobs), Counter(), threading.Condition(), cfg.max_jobs_per_task

    def next_job():
        with cond:
            while pending:
                for i, job in enumerate(pending):
                    if running[job[0]] < cap:
                        running[job[0]] += 1
                        return pending.pop(i)
                cond.wait()
        return None

    def loop(display):
        while (job := next_job()) is not None:
            try:
                work(*job, display)
            finally:
                with cond:
                    running[job[0]] -= 1
                    cond.notify_all()

    with Display(title, len(jobs), workers, skipped) as display, ThreadPoolExecutor(workers) as pool:
        futures = [pool.submit(loop, display) for _ in range(workers)]
        try:
            for f in as_completed(futures):
                f.result()
        except KeyboardInterrupt:
            with cond:
                pending.clear()
                cond.notify_all()
            remove_running()
            raise
        finally:
            if log:
                errors.parent.mkdir(parents=True, exist_ok=True)
                with errors.open("a") as f:
                    f.write(f"# {time.strftime('%Y-%m-%d %H:%M:%S')}\n" + "".join(log))
    if log:
        print(f"{len(log)} jobs failed; see {errors}")
    return dict(workers=workers, jobs=len(jobs), skipped=skipped, errors=len(log))
