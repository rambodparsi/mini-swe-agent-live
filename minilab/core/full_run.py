"""Named full runs over a whole split, run in batches you choose as you go.

python -m minilab.core.full_run start <name> -c swebench.yaml -c minilab/configs/swelive.yaml -c <experiment>.yaml \\
    --subset data/SWE-bench-Live --split lite -w 4      # first 5 tasks, then a menu
python -m minilab.core.full_run continue <name>        # menu: next 10 / a number / the rest / stop
python -m minilab.core.full_run list                   # all full runs and their progress

Everything of one full run lives in runs/full_runs/<name>/: full_run.json (settings, fixed task order, batches),
config.json, preds.json, <task>/<task>.traj.json, eval/<task>/report.json.
Each task is evaluated right after the agent finishes it, then its Docker image is removed.
"""

import json
import random
import re
import subprocess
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


def task_state(folder: Path, task: str, preds: dict) -> dict:
    """What is on disk for one task: done (in preds.json), outcome, exit status and cost."""
    trajs = [json.loads(p.read_text()) for p in (folder / task).glob("**/*.traj.json")]
    report = folder / "eval" / task / "report.json"
    patch = (preds.get(task) or {}).get("model_patch") or ""
    if task not in preds:
        outcome = "todo"
    elif not patch.strip():
        outcome = "empty"
    elif report.exists():
        outcome = "resolved" if json.loads(report.read_text()).get("resolved") else "failed"
    else:
        outcome = "not evaluated"
    return {
        "done": task in preds,
        "outcome": outcome,
        "exit_status": trajs[0]["info"].get("exit_status", "") if trajs else "",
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


def evaluate_task(folder: Path, manifest: dict, row: dict, config: dict) -> None:
    """Evaluate one finished task with the SWE-bench-Live evaluator, which then removes the image; empty patches are not evaluated."""
    task = row["instance_id"]
    patch = read_preds(folder).get(task, {}).get("model_patch") or ""
    image = get_swebench_docker_image_name(
        row, config.get("run", {}).get("image_name_template", DEFAULT_IMAGE_NAME_TEMPLATE)
    )
    ev = manifest["evaluation"]
    if not ev["enabled"] or not patch.strip():
        if ev["remove_images"]:
            remove_image(image)
        return
    pred_file = folder / "eval" / "_preds" / f"{task}.json"
    pred_file.parent.mkdir(parents=True, exist_ok=True)
    pred_file.write_text(json.dumps({task: {"instance_id": task, "model_patch": patch}}))
    cmd = [ev["python"], "-m", "evaluation.evaluation", "--dataset", manifest["dataset"], "--split", manifest["split"]]
    cmd += [
        "--platform",
        "linux",
        "--patch_dir",
        str(pred_file.absolute()),
        "--output_dir",
        str((folder / "eval").absolute()),
    ]
    cmd += ["--workers", "1", "--overwrite", "0", "--instance_ids", task] + (
        ["--remove-image"] if ev["remove_images"] else []
    )
    with (folder / "eval" / f"{task}.log").open("w") as log:
        subprocess.run(cmd, cwd=ev["dir"], stdout=log, stderr=subprocess.STDOUT)
    if ev["remove_images"]:
        remove_image(image)  # the evaluator removes it too; this also covers an evaluator crash


def summary(folder: Path, manifest: dict, batch: list[str] | None = None) -> str:
    order = manifest["order"]
    s = states(folder, order)
    done = [t for t in order if s[t]["done"]]
    total_cost = sum(s[t]["cost"] for t in order)
    out = Counter(s[t]["outcome"] for t in done)
    evaluated = out["resolved"] + out["failed"] + out["empty"]
    lines = []
    if batch is not None:
        b = Counter(s[t]["outcome"] for t in batch)
        ex = Counter(s[t]["exit_status"] for t in batch)
        lines.append(
            f"Batch done: {len(batch)} tasks · resolved {b['resolved']} · failed {b['failed']} · empty {b['empty']}"
            f" · not evaluated {b['not evaluated'] + b['todo']} · exit statuses {dict(ex)} · ${sum(s[t]['cost'] for t in batch):.2f}"
        )
    lines.append(
        f"{manifest['name']}: {len(done)}/{len(order)} done, {len(order) - len(done)} left · resolved {out['resolved']}/{evaluated}"
        f" evaluated · not evaluated {out['not evaluated']} · total ${total_cost:.2f}"
    )
    return "\n".join(lines)


def run_batch(folder: Path, manifest: dict, size: int, workers: int) -> None:
    """Evaluate finished-but-unevaluated tasks, then run the next `size` tasks in the fixed order."""
    config = json.loads((folder / "config.json").read_text())
    load_modules(config.get("minilab", {}).get("modules", {}))
    rows = load_rows(manifest)
    s = states(folder, manifest["order"])
    if manifest["evaluation"]["enabled"] and (
        late := [t for t in manifest["order"] if s[t]["outcome"] == "not evaluated"]
    ):
        logger.info(f"Evaluating {len(late)} earlier tasks that have no evaluation yet...")
        for t in late:
            evaluate_task(folder, manifest, rows[t], config)
    batch = [t for t in manifest["order"] if not s[t]["done"]][:size]
    if not batch:
        return
    entry = {
        "batch": len(manifest["batches"]) + 1,
        "tasks": batch,
        "workers": workers,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "finished": None,
    }
    manifest["batches"].append(entry)
    save_manifest(folder, manifest)
    started = time.time()
    run_instances(
        [rows[t] for t in batch], folder, config, workers, manifest["attempts"],
        after=lambda row: evaluate_task(folder, manifest, row, config),
    )  # fmt: skip
    s = states(folder, batch)
    entry |= {
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "minutes": round((time.time() - started) / 60, 1),
        "cost": round(sum(v["cost"] for v in s.values()), 4),
        "outcomes": dict(Counter(v["outcome"] for v in s.values())),
    }
    save_manifest(folder, manifest)
    print(f"\n{summary(folder, manifest, batch)} · batch took {entry['minutes']} min")


def batches(folder: Path, manifest: dict, workers: int, first: int | None) -> None:
    """Run `first` tasks (if given), then ask for the next batch until the user stops or nothing is left."""
    size = first
    while True:
        if size:
            run_batch(folder, manifest, size, workers)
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
    evaluate: bool = typer.Option(True, "--evaluate/--no-evaluate", help="Evaluate each task right after it is done"),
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
    if evaluate and not (eval_dir / "evaluation" / "evaluation.py").exists():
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
        "evaluation": {"enabled": evaluate, "remove_images": remove_images, "dir": str(eval_dir.absolute()), "python": str(eval_python.absolute())},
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
    print(f"Full run {name}: {len(order)} tasks in a fixed random order (seed {seed}) → {folder}")
    batches(folder, manifest, workers, first)


@app.command("continue")
def continue_(
    name: str = typer.Argument(..., help="Name of the full run"),
    workers: int = typer.Option(4, "-w", "--workers", help="Tasks run in parallel"),
    next_n: int | None = typer.Option(None, "--next", help="Run this many tasks without the menu, then stop"),
) -> None:
    folder = run_dir(name)
    if not (folder / "full_run.json").exists():
        raise typer.BadParameter(f"No full run {name!r} in {FULL_RUNS}; see: python -m minilab.core.full_run list")
    manifest = load_manifest(folder)
    add_file_handler(folder / "minilab.log")
    print(summary(folder, manifest))
    if next_n is not None:
        run_batch(folder, manifest, next_n, workers)
        return
    batches(folder, manifest, workers, None)


@app.command("list")
def list_() -> None:
    for folder in sorted(p.parent for p in FULL_RUNS.glob("*/full_run.json")):
        manifest = load_manifest(folder)
        print(f"{summary(folder, manifest)} · model {manifest['model']} · {len(manifest['batches'])} batches · created {manifest['created']}")


if __name__ == "__main__":
    app()
