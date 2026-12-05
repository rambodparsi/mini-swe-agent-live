"""Named full runs over a whole split, run in batches you choose as you go.

python -m minilab.core.full_run start <name> -c swebench.yaml -c minilab/configs/swelive.yaml -c <experiment>.yaml \\
    --subset data/SWE-bench-Live --split lite -w 4      # first 5 tasks, then a menu
python -m minilab.core.full_run continue <name>        # menu: next 10 / a number / the rest / stop
python -m minilab.core.full_run list                   # all full runs and their progress

python -m minilab.core.full_run summary <name>         # rewrite and show summary.md / tasks.csv

Everything of one full run lives in runs/full_runs/<name>/: full_run.json (settings, fixed task order, batches),
config.json, preds.json, <task>/<task>.traj.json, eval/<task>/report.json (agent patch), eval_gold/<task>/report.json
(gold patch), summary.md and tasks.csv. Per task: agent → evaluation of its patch → evaluation of the gold patch in the
same image → image removed. Batches larger than --chunk (10) run in chunks, with cleanup and records after each.
"""

import concurrent.futures
import csv
import json
import os
import random
import re
import shutil
import signal
import subprocess
import threading
import time
from collections import Counter
from pathlib import Path

import typer

from minilab.core.module import load_modules
from minilab.core.runner import RUNS, check_config, log_run, run_instances, write_run_files
from minisweagent.config import get_config_from_spec
from minisweagent.run.benchmarks.swebench import (
    _OUTPUT_FILE_LOCK,
    DATASET_MAPPING,
    DEFAULT_IMAGE_NAME_TEMPLATE,
    get_swebench_docker_image_name,
)
from minisweagent.utils.log import add_file_handler, logger
from minisweagent.utils.serialize import UNSET, recursive_merge

app = typer.Typer(rich_markup_mode="rich", add_completion=False)
FULL_RUNS = RUNS / "full_runs"
MENU = "  [1] next 10 tasks\n  [2] choose a number\n  [3] all remaining ({left})\n  [q] stop here"


def run_dir(name: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        raise typer.BadParameter(f"{name!r}: use letters, digits, '.', '_' and '-' only")
    return FULL_RUNS / name


def load_manifest(folder: Path) -> dict:
    return json.loads((folder / "full_run.json").read_text())


def save_manifest(folder: Path, manifest: dict) -> None:
    tmp = folder / "full_run.json.tmp"
    tmp.write_text(json.dumps(manifest, indent=2))
    tmp.replace(folder / "full_run.json")


def load_rows(manifest: dict) -> dict[str, dict]:
    from datasets import load_dataset

    return {r["instance_id"]: dict(r) for r in load_dataset(manifest["dataset"], split=manifest["split"])}


def report_outcome(report: Path, passed: str, failed: str) -> str | None:
    if report.exists():
        return passed if json.loads(report.read_text()).get("resolved") else failed
    return "timeout" if (report.parent / "timeout.json").exists() else None


def task_state(folder: Path, task: str, preds: dict) -> dict:
    """What is on disk for one task: done (in preds.json), agent outcome, gold outcome, exit status and cost."""
    trajs = [json.loads(p.read_text()) for p in (folder / task).glob("**/*.traj.json")]
    patch = (preds.get(task) or {}).get("model_patch") or ""
    if task not in preds:
        outcome = "todo"
    elif not patch.strip():
        outcome = "empty"
    else:
        outcome = report_outcome(folder / "eval" / task / "report.json", "resolved", "failed") or "not evaluated"
    gold = report_outcome(folder / "eval_gold" / task / "report.json", "pass", "fail") or "not evaluated"
    return {
        "done": task in preds,
        "outcome": outcome,
        "gold": gold,
        "exit_status": trajs[0]["info"].get("exit_status", "") if trajs else "",
        "steps": trajs[0]["info"].get("model_stats", {}).get("api_calls", "") if trajs else "",
        "cost": sum(t["info"].get("model_stats", {}).get("instance_cost", 0) for t in trajs),
    }


def read_preds(folder: Path) -> dict:
    with _OUTPUT_FILE_LOCK:  # the same lock the workers hold while writing preds.json
        return json.loads((folder / "preds.json").read_text()) if (folder / "preds.json").exists() else {}


def states(folder: Path, tasks: list[str]) -> dict[str, dict]:
    preds = read_preds(folder)
    return {t: task_state(folder, t, preds) for t in tasks}


def remove_image(image: str) -> None:
    subprocess.run(["docker", "rmi", "-f", image], capture_output=True)


_RUNNING: dict[int, str] = {}  # process group of each running evaluator → its Docker image
_STOPPING = threading.Event()  # set on Ctrl-c / kill: no new evaluator may start


def remove_containers(image: str) -> None:
    ids = subprocess.run(
        ["docker", "ps", "-q", "--filter", f"ancestor={image}"], capture_output=True, text=True
    ).stdout.split()
    if ids:
        subprocess.run(["docker", "rm", "-f", *ids], capture_output=True)


def stop_evaluations(*_) -> None:
    """Stop every running evaluator and its containers. Evaluators run in their own process group (so a hanging one can
    be stopped), so Ctrl-c does not reach them; this runs on Ctrl-c, kill and hang-up instead."""
    _STOPPING.set()
    for pgid, image in list(_RUNNING.items()):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        remove_containers(image)
    _RUNNING.clear()


def stop_on_signals() -> None:
    def handler(signum, frame):
        stop_evaluations()
        signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, handler)


def run_evaluator(
    manifest: dict, task: str, patch_dir: str, output_dir: Path, log: Path, image: str, kind: str
) -> None:
    """One evaluator run; stopped after evaluation.timeout_minutes, which leaves <output_dir>/<task>/timeout.json."""
    ev = manifest["evaluation"]
    minutes = ev.get("timeout_minutes", 180)
    cmd = [ev["python"], "-m", "evaluation.evaluation", "--dataset", manifest["dataset"], "--split", manifest["split"]]
    cmd += ["--platform", "linux", "--patch_dir", patch_dir, "--output_dir", str(output_dir.absolute())]
    cmd += ["--workers", "1", "--overwrite", "0", "--instance_ids", task]
    output_dir.mkdir(parents=True, exist_ok=True)
    if _STOPPING.is_set():
        return
    logger.info(f"Evaluating {task} ({kind})...")
    t0 = time.time()
    with log.open("w") as f:
        proc = subprocess.Popen(cmd, cwd=ev["dir"], stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        _RUNNING[proc.pid] = image
        if _STOPPING.is_set():  # stopping began while this one was starting
            stop_evaluations()
        try:
            proc.wait(timeout=minutes * 60)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            remove_containers(image)
            (output_dir / task).mkdir(parents=True, exist_ok=True)
            (output_dir / task / "timeout.json").write_text(
                json.dumps({"timeout_minutes": minutes, "stopped": time.strftime("%Y-%m-%dT%H:%M:%S")})
            )
    _RUNNING.pop(proc.pid, None)
    result = report_outcome(output_dir / task / "report.json", "resolved", "not resolved") or "no report (see log)"
    logger.info(f"Evaluated {task} ({kind}): {result} in {(time.time() - t0) / 60:.0f} min")


def evaluate_task(folder: Path, manifest: dict, row: dict, config: dict) -> None:
    """Evaluate the agent's patch (if any and not done yet), then the gold patch (if not done yet), in the same
    Docker image; then remove the image."""
    task, ev = row["instance_id"], manifest["evaluation"]
    image = get_swebench_docker_image_name(
        row, config.get("run", {}).get("image_name_template", DEFAULT_IMAGE_NAME_TEMPLATE)
    )
    patch = read_preds(folder).get(task, {}).get("model_patch") or ""
    if ev["enabled"] and patch.strip() and report_outcome(folder / "eval" / task / "report.json", "", "") is None:
        pred_file = folder / "eval" / "_preds" / f"{task}.json"
        pred_file.parent.mkdir(parents=True, exist_ok=True)
        pred_file.write_text(json.dumps({task: {"instance_id": task, "model_patch": patch}}))
        run_evaluator(
            manifest,
            task,
            str(pred_file.absolute()),
            folder / "eval",
            folder / "eval" / f"{task}.log",
            image,
            "agent patch",
        )
    if ev.get("gold", True) and report_outcome(folder / "eval_gold" / task / "report.json", "", "") is None:
        run_evaluator(
            manifest, task, "gold", folder / "eval_gold", folder / "eval_gold" / f"{task}.log", image, "gold patch"
        )
    if ev["remove_images"]:
        remove_image(image)


def cleanup() -> str:
    """Remove stopped agent containers left by crashes; return the free space where Docker keeps its images."""
    ids = subprocess.run(
        ["docker", "ps", "-aq", "--filter", "name=minisweagent-", "--filter", "status=exited"],
        capture_output=True,
        text=True,
    ).stdout.split()
    if ids:
        subprocess.run(["docker", "rm", "-f", *ids], capture_output=True)
    root = subprocess.run(
        ["docker", "info", "--format", "{{.DockerRootDir}}"], capture_output=True, text=True
    ).stdout.strip()
    return f"{shutil.disk_usage(root or '/').free / 1e9:.0f} GB free for Docker"


def numbers(s: dict[str, dict], tasks: list[str]) -> dict:
    """Headline numbers over finished tasks: resolved, gold pass, and resolved among tasks whose gold patch passes."""
    done = [t for t in tasks if s[t]["done"]]
    solvable = [t for t in done if s[t]["gold"] == "pass"]
    return {
        "done": len(done),
        "resolved": sum(s[t]["outcome"] == "resolved" for t in done),
        "gold_pass": len(solvable),
        "gold_fail": sum(s[t]["gold"] == "fail" for t in done),
        "gold_timeout": sum(s[t]["gold"] == "timeout" for t in done),
        "gold_unknown": sum(s[t]["gold"] == "not evaluated" for t in done),
        "resolved_solvable": sum(s[t]["outcome"] == "resolved" for t in solvable),
        "not_evaluated": sum(s[t]["outcome"] == "not evaluated" for t in done),
        "cost": sum(s[t]["cost"] for t in done),
    }


def pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else f"{a}/0"


def summary(folder: Path, manifest: dict, batch: list[str] | None = None) -> str:
    order = manifest["order"]
    s = states(folder, order)
    n = numbers(s, order)
    lines = []
    if batch is not None:
        b = numbers(s, batch)
        lines.append(
            f"Batch done: {b['done']} tasks · resolved {pct(b['resolved'], b['done'])} · gold passes {b['gold_pass']}"
            f" → resolved {pct(b['resolved_solvable'], b['gold_pass'])} of those · ${b['cost']:.2f}"
        )
    lines.append(
        f"{manifest['name']}: {n['done']}/{len(order)} done, {len(order) - n['done']} left · resolved {pct(n['resolved'], n['done'])}"
        f" · gold passes {n['gold_pass']} (fails {n['gold_fail']}, timeout {n['gold_timeout']}, unknown {n['gold_unknown']})"
        f" → resolved {pct(n['resolved_solvable'], n['gold_pass'])} of those · total ${n['cost']:.2f}"
    )
    return "\n".join(lines)


def write_report(folder: Path, manifest: dict) -> None:
    """summary.md and tasks.csv: every task with its agent and gold outcome, in run order."""
    order = manifest["order"]
    s = states(folder, order)
    batch_of = {t: b["batch"] for b in manifest["batches"] for t in b["tasks"]}
    fields = ["order", "instance_id", "batch", "agent", "gold", "exit_status", "steps", "cost"]
    rows = [
        [
            i,
            t,
            batch_of.get(t, ""),
            s[t]["outcome"],
            s[t]["gold"],
            s[t]["exit_status"],
            s[t]["steps"],
            f"{s[t]['cost']:.4f}",
        ]
        for i, t in enumerate(order, 1)
    ]
    with (folder / "tasks.csv").open("w", newline="") as f:
        csv.writer(f).writerows([fields, *rows])
    n = numbers(s, order)
    both = Counter((s[t]["outcome"], s[t]["gold"]) for t in order if s[t]["done"])
    agent_rows = ["resolved", "failed", "empty", "timeout", "not evaluated"]
    gold_cols = ["pass", "fail", "timeout", "not evaluated"]
    cross = "\n".join(
        ["| agent \\ gold | " + " | ".join(gold_cols) + " | total |", "|---|" + "---|" * (len(gold_cols) + 1)]
        + [
            f"| {a} | " + " | ".join(str(both[a, g]) for g in gold_cols) + f" | {sum(both[a, g] for g in gold_cols)} |"
            for a in agent_rows
        ]
    )
    done_rows = [r for r in rows if s[r[1]]["done"]]
    lines = [
        f"# Full run {manifest['name']}",
        "",
        f"Model `{manifest['model']}` · dataset `{Path(manifest['dataset']).name}` [{manifest['split']}] · seed {manifest['seed']}"
        f" · created {manifest['created']} · {len(manifest['batches'])} batches · updated {time.strftime('%Y-%m-%dT%H:%M:%S')}",
        "",
        "## Summary",
        "",
        "| | |",
        "|---|---|",
        f"| Tasks done | {n['done']}/{len(order)} |",
        f"| Resolved (agent) | {pct(n['resolved'], n['done'])} |",
        f"| Gold patch passes on this machine | {pct(n['gold_pass'], n['done'])} (fails {n['gold_fail']}, timeout {n['gold_timeout']}, not evaluated {n['gold_unknown']}) |",
        f"| **Resolved among tasks whose gold patch passes** | **{pct(n['resolved_solvable'], n['gold_pass'])}** |",
        f"| Agent patches not evaluated yet | {n['not_evaluated']} |",
        f"| Cost | ${n['cost']:.2f} |",
        "",
        "Gold = the reference fix from the dataset, evaluated in the same Docker image. A task whose gold patch fails",
        "here cannot be resolved on this machine (e.g. tests that need the internet), so the last rate is the fair one.",
        f"Timeout = the evaluation ran longer than {manifest['evaluation'].get('timeout_minutes', 180)} minutes and was stopped; it is not retried.",
        "",
        "## Agent outcome × gold outcome (finished tasks)",
        "",
        cross,
        "",
        "## Tasks (finished, in run order)",
        "",
        "| # | instance_id | batch | agent | gold | exit status | steps | cost |",
        "|---|---|---|---|---|---|---|---|",
        *[f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | ${float(r[7]):.2f} |" for r in done_rows],
        "",
        "All tasks, including those not run yet: `tasks.csv`.",
        "",
    ]
    (folder / "summary.md").write_text("\n".join(lines))


def run_batch(folder: Path, manifest: dict, size: int, workers: int, chunk: int = 10) -> None:
    """Finish evaluations of earlier tasks, then run the next `size` tasks in chunks of `chunk`: after each chunk
    everything is evaluated, images and leftover containers are removed, and the records are written."""
    config = json.loads((folder / "config.json").read_text())
    load_modules(config.get("minilab", {}).get("modules", {}))
    rows = load_rows(manifest)
    s = states(folder, manifest["order"])
    ev = manifest["evaluation"]
    late = [
        t
        for t in manifest["order"]
        if s[t]["done"]
        and (
            (ev["enabled"] and s[t]["outcome"] == "not evaluated")
            or (ev.get("gold", True) and s[t]["gold"] == "not evaluated")
        )
    ]
    if late:
        print(f"Evaluating {len(late)} finished tasks that miss an evaluation (agent or gold), {workers} at a time...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            list(executor.map(lambda t: evaluate_task(folder, manifest, rows[t], config), late))
        write_report(folder, manifest)
    batch = [t for t in manifest["order"] if not s[t]["done"]][:size]
    if not batch:
        return
    entry = {
        "batch": len(manifest["batches"]) + 1,
        "tasks": batch,
        "workers": workers,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "finished": None,
        "chunks": [],
    }
    manifest["batches"].append(entry)
    save_manifest(folder, manifest)
    started = time.time()
    for i in range(0, len(batch), chunk):
        part, t0 = batch[i : i + chunk], time.time()
        run_instances(
            [rows[t] for t in part], folder, config, workers, manifest["attempts"],
            after=lambda row: evaluate_task(folder, manifest, row, config),
        )  # fmt: skip
        free = cleanup()
        entry["chunks"].append(
            {
                "tasks": len(part),
                "finished": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "minutes": round((time.time() - t0) / 60, 1),
            }
        )
        save_manifest(folder, manifest)
        write_report(folder, manifest)
        if len(batch) > chunk:
            print(
                f"\nChunk {len(entry['chunks'])}/{-(-len(batch) // chunk)} done ({min(i + chunk, len(batch))}/{len(batch)} tasks of this batch) · {free}"
            )
    s = states(folder, batch)
    entry |= {
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "minutes": round((time.time() - started) / 60, 1),
        "cost": round(sum(v["cost"] for v in s.values()), 4),
        "outcomes": dict(Counter(v["outcome"] for v in s.values())),
        "gold": dict(Counter(v["gold"] for v in s.values())),
    }
    save_manifest(folder, manifest)
    write_report(folder, manifest)
    print(f"\n{summary(folder, manifest, batch)} · batch took {entry['minutes']} min")
    print(f"Details: {folder / 'summary.md'}")


def batches(folder: Path, manifest: dict, workers: int, first: int | None, chunk: int) -> None:
    """Run `first` tasks (if given), then ask for the next batch until the user stops or nothing is left."""
    size = first
    while True:
        if size:
            run_batch(folder, manifest, size, workers, chunk)
        left = sum(not v["done"] for v in states(folder, manifest["order"]).values())
        if not left:
            print(f"All {len(manifest['order'])} tasks done.")
            return
        print(MENU.format(left=left))
        choice = typer.prompt("Next", default="1").strip().lower()
        if choice == "q":
            print(f"Stopped. Continue with: python -m minilab.core.full_run continue {manifest['name']}")
            return
        size = {"1": 10, "3": left}.get(choice) or (typer.prompt("How many tasks", type=int) if choice == "2" else 0)


# fmt: off
@app.command()
def start(
    name: str = typer.Argument(..., help="Name of the full run (folder runs/full_runs/<name>)"),
    config_spec: list[str] = typer.Option(..., "-c", "--config", help="Config files or key=value pairs, merged in order"),
    subset: str = typer.Option("data/SWE-bench-Live", "--subset", help="Dataset name or local copy"),
    split: str = typer.Option("lite", "--split", help="Dataset split"),
    model: str | None = typer.Option(None, "-m", "--model", help="Model to use"),
    seed: int = typer.Option(42, "--seed", help="Seed of the fixed random task order"),
    first: int = typer.Option(5, "--first", help="Tasks in the first batch"),
    workers: int = typer.Option(4, "-w", "--workers", help="Tasks run in parallel"),
    attempts: int = typer.Option(1, "--attempts", help="Independent attempts per task (best-of-N)"),
    chunk: int = typer.Option(10, "--chunk", help="Batches larger than this run in chunks of this size, with cleanup in between"),
    evaluate: bool = typer.Option(True, "--evaluate/--no-evaluate", help="Evaluate each task right after it is done"),
    gold: bool = typer.Option(True, "--gold/--no-gold", help="Also evaluate the dataset's gold patch of each task"),
    eval_timeout: float = typer.Option(180, "--eval-timeout", help="Minutes one evaluation may take before it is stopped"),
    remove_images: bool = typer.Option(True, "--remove-images/--keep-images", help="Remove each task's Docker image when it is done"),
    eval_dir: Path = typer.Option(Path("../SWE-bench-Live"), "--eval-dir", help="SWE-bench-Live checkout"),
    eval_python: Path | None = typer.Option(None, "--eval-python", help="Evaluator Python (default: <eval-dir>/.venv/bin/python)"),
) -> None:
    # fmt: on
    folder = run_dir(name)
    if folder.exists():
        raise typer.BadParameter(f"{folder} exists; continue it with: python -m minilab.core.full_run continue {name}")
    config = recursive_merge(*[get_config_from_spec(spec) for spec in config_spec], {"model": {"model_name": model or UNSET}})
    check_config(config)
    eval_python = eval_python or eval_dir / ".venv" / "bin" / "python"
    if (evaluate or gold) and not (eval_dir / "evaluation" / "evaluation.py").exists():
        raise typer.BadParameter(f"SWE-bench-Live evaluator not found in {eval_dir} (use --eval-dir or --no-evaluate)")
    dataset = DATASET_MAPPING.get(subset, subset)
    dataset = str(Path(dataset).absolute()) if Path(dataset).exists() else dataset
    manifest = {
        "name": name,
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "config_spec": config_spec,
        "model": config.get("model", {}).get("model_name"),
        "dataset": dataset,
        "split": split,
        "seed": seed,
        "attempts": attempts,
        "evaluation": {"enabled": evaluate, "gold": gold, "timeout_minutes": eval_timeout, "remove_images": remove_images, "dir": str(eval_dir.absolute()), "python": str(eval_python.absolute())},
        "order": [],
        "batches": [],
    }
    order = sorted(load_rows(manifest))
    random.Random(seed).shuffle(order)
    manifest["order"] = order
    folder.mkdir(parents=True)
    write_run_files(folder, config, dataset, split)
    save_manifest(folder, manifest)
    add_file_handler(folder / "minilab.log")
    log_run(RUNS, folder, config, f"full_run:{name}", len(order))
    stop_on_signals()
    print(f"Full run {name}: {len(order)} tasks in a fixed random order (seed {seed}) → {folder}")
    batches(folder, manifest, workers, first, chunk)


@app.command("continue")
def continue_(
    name: str = typer.Argument(..., help="Name of the full run"),
    workers: int = typer.Option(4, "-w", "--workers", help="Tasks run in parallel"),
    next_n: int | None = typer.Option(None, "--next", help="Run this many tasks without the menu, then stop"),
    chunk: int = typer.Option(10, "--chunk", help="Batches larger than this run in chunks of this size, with cleanup in between"),
    eval_timeout: float | None = typer.Option(None, "--eval-timeout", help="Minutes one evaluation may take (stored for this full run; default 180)"),
) -> None:
    folder = run_dir(name)
    if not (folder / "full_run.json").exists():
        raise typer.BadParameter(f"No full run {name!r} in {FULL_RUNS}; see: python -m minilab.core.full_run list")
    stop_on_signals()
    manifest = load_manifest(folder)
    if eval_timeout is not None:
        manifest["evaluation"]["timeout_minutes"] = eval_timeout
        save_manifest(folder, manifest)
    add_file_handler(folder / "minilab.log")
    print(summary(folder, manifest))
    if next_n is not None:
        run_batch(folder, manifest, next_n, workers, chunk)
        return
    batches(folder, manifest, workers, None, chunk)


@app.command("list")
def list_() -> None:
    for folder in sorted(p.parent for p in FULL_RUNS.glob("*/full_run.json")):
        manifest = load_manifest(folder)
        print(f"{summary(folder, manifest)} · model {manifest['model']} · {len(manifest['batches'])} batches · created {manifest['created']}")


@app.command("summary")
def summary_(name: str = typer.Argument(..., help="Name of the full run")) -> None:
    """Rewrite summary.md and tasks.csv from what is on disk, and print the headline."""
    folder = run_dir(name)
    manifest = load_manifest(folder)
    write_report(folder, manifest)
    print(f"{summary(folder, manifest)}\nDetails: {folder / 'summary.md'} and {folder / 'tasks.csv'}")


if __name__ == "__main__":
    app()
