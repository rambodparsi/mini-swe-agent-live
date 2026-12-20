import hashlib
import json
import queue
import subprocess
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from swe_patch_evaluator import records
from swe_patch_evaluator.config import load_config, load_dataset, load_tasks
from swe_patch_evaluator.display import Display
from swe_patch_evaluator.normalize import normalize
from swe_patch_evaluator.runner import Job, docker, evaluate, image_of

app = typer.Typer(add_completion=False, help="Evaluate SWE-bench-Live patches in Docker, after optional normalization.")
console = Console()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def prepare(cfg, dataset: dict, task_ids: list[str], d: Path) -> tuple[list[Job], list[dict]]:
    jobs, rows = [], []
    for sub in cfg.submissions:
        preds = None if sub.preds == "gold" else json.loads(Path(sub.preds).read_text())
        for tid in task_ids:
            if preds is not None and tid not in preds:
                continue
            original = dataset[tid]["patch"] if preds is None else preds[tid].get("model_patch") or ""
            patch, info = normalize(original, cfg.repair_stripped_context, cfg.drop_test_files,
                                    dataset[tid]["test_patch"])
            task_dir = d / sub.name / "tasks" / tid
            task_dir.mkdir(parents=True, exist_ok=True)
            (task_dir / "patch.original.diff").write_text(original)
            rows.append({"submission": sub.name, "instance_id": tid, "changed": patch != original,
                         "empty": not original.strip(), "restored_context_lines": info["restored_context_lines"],
                         "dropped_test_files": ";".join(info["dropped_test_files"]),
                         "original_sha": sha(original), "normalized_sha": sha(patch)})
            jobs.append(Job(sub.name, dataset[tid], patch, task_dir))
    return interleave(jobs), rows


def interleave(jobs: list[Job]) -> list[Job]:
    """Round-robin over repositories, so tasks of one heavy repository do not all run at the same time."""
    by_repo: dict[str, list[Job]] = {}
    for j in jobs:
        by_repo.setdefault(j.instance["repo"], []).append(j)
    queues = sorted(by_repo.values(), key=len, reverse=True)
    return [q[i] for i in range(max(map(len, queues), default=0)) for q in queues if i < len(q)]


@app.command()
def run(
    config: Path = typer.Argument(..., exists=True, help="Run config (see config_example.yaml)"),
    tasks: str = typer.Option(None, help="Comma-separated task IDs; overrides the config"),
    workers: int = typer.Option(None, help="Parallel containers; overrides the config"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Normalize and check images only; no evaluation"),
):
    """Normalize the patches of every submission and evaluate them; results go to a new timestamped run folder."""
    cfg = load_config(config)
    if tasks:
        cfg.tasks = tasks.split(",")
    cfg.workers = workers or cfg.workers
    cfg.container_prefix = f"spe-{uuid.uuid4().hex[:6]}"
    for sub in cfg.submissions:
        if sub.reference and not Path(sub.reference).exists():
            console.print(f"[yellow]Reference for {sub.name} not found, no comparison: {sub.reference}")
            sub.reference = None
    dataset = load_dataset(cfg.dataset, cfg.split)
    task_ids = load_tasks(cfg, list(dataset))
    d = records.run_dir(cfg, config)
    jobs, norm_rows = prepare(cfg, dataset, task_ids, d)
    records.write_table(d / "normalization.csv", norm_rows, list(norm_rows[0]) if norm_rows else ["submission"])
    env, started = records.environment(cfg), records.now()
    changed = sum(r["changed"] for r in norm_rows)
    console.print(f"[bold]{cfg.run_name}[/]: {len(jobs)} jobs ({len(task_ids)} tasks × {len(cfg.submissions)} "
                  f"submissions), {changed} patches changed by normalization → {d}")
    if dry_run:
        images = sorted({image_of(j.instance) for j in jobs if j.patch.strip()})
        missing = [i for i in images if docker("image", "inspect", i).returncode] if env["docker"] else images
        console.print(f"Images: {len(images) - len(missing)}/{len(images)} present locally"
                      + ("" if env["docker"] else " (Docker not reachable)"))
        (d / "run.json").write_text(json.dumps({"dry_run": True, "started": started, "environment": env,
                                                "missing_images": missing}, indent=1))
        return
    free = queue.Queue()
    for w in range(1, cfg.workers + 1):
        free.put(w)

    def work(job: Job, display: Display) -> tuple[int, dict]:
        w = free.get()
        try:
            return w, evaluate(job, cfg, display.phase(w, job.submission, job.instance["instance_id"]))
        finally:
            free.put(w)

    done: list[dict] = []
    interrupted = False
    with Display(cfg.run_name, len(jobs), cfg.workers) as display, ThreadPoolExecutor(cfg.workers) as pool:
        futures = [pool.submit(work, j, display) for j in jobs]
        try:
            for f in as_completed(futures):
                w, rec = f.result()
                done.append(rec)
                display.finished(w, rec)
        except KeyboardInterrupt:
            interrupted = True
            for f in futures:
                f.cancel()
            names = docker("ps", "-aq", "-f", f"name={cfg.container_prefix}-").stdout.split()
            if names:
                subprocess.run(["docker", "rm", "-f", *names], capture_output=True)
    summaries = {}
    for sub in cfg.submissions:
        recs = sorted((r for r in done if r["submission"] == sub.name), key=lambda r: r["instance_id"])
        summaries[sub.name] = records.write_submission(
            d / sub.name, sub, recs, [r for r in norm_rows if r["submission"] == sub.name])
    finished = records.now()
    records.write_table(d / "outcomes.csv", sorted(done, key=lambda r: (r["submission"], r["instance_id"])),
                        records.COLUMNS)
    (d / "summary.md").write_text(records.summary_md(cfg, env, started, finished, summaries))
    entry = {"run_name": cfg.run_name, "started": started, "finished": finished, "interrupted": interrupted,
             "jobs": len(jobs), "completed": len(done), "environment": env,
             "summaries": {k: {x: v[x] for x in ("tasks", "resolved", "reasons")} for k, v in summaries.items()}}
    (d / "run.json").write_text(json.dumps(entry | {"config": cfg.source}, indent=1))
    records.append_history(cfg, d, entry)
    show_summary(summaries, d, interrupted)


def show_summary(summaries: dict, d: Path, interrupted: bool) -> None:
    table = Table(title="Outcome reasons" + (" (interrupted; rerun to resume from the cache)" if interrupted else ""))
    table.add_column("reason")
    for name in summaries:
        table.add_column(name, justify="right")
    reasons = sorted({k for s in summaries.values() for k in s["reasons"]})
    for k in reasons:
        table.add_row(k, *[str(s["reasons"].get(k, 0)) for s in summaries.values()])
    table.add_row("[bold]resolved / tasks", *[f"[bold]{s['resolved']}/{s['tasks']}" for s in summaries.values()])
    console.print(table)
    for name, s in summaries.items():
        if "reference" in s:
            r = s["reference"]
            console.print(f"{name} vs reference: +{len(r['now_resolved'])} now resolved, "
                          f"-{len(r['no_longer_resolved'])} no longer resolved")
    console.print(f"Run folder: {d}")


@app.command()
def history(output_dir: Path = typer.Argument(..., exists=True, help="The output_dir of a config")):
    """List earlier runs from <output_dir>/runs.jsonl."""
    table = Table()
    for col in ("run", "started", "jobs", "resolved", "interrupted"):
        table.add_column(col)
    for line in (output_dir / "runs.jsonl").read_text().splitlines():
        e = json.loads(line)
        res = ", ".join(f"{k} {v['resolved']}/{v['tasks']}" for k, v in e["summaries"].items())
        table.add_row(e["run"], e["started"], f"{e['completed']}/{e['jobs']}", res, str(e["interrupted"]))
    console.print(table)


if __name__ == "__main__":
    app()
