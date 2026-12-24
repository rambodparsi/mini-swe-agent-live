"""Sample sets and runs. Every set of tasks has its own folder under the config's `output`, named by its number of
tasks and a hash of their ids; every run of the set has its own folder in it (run_1, run_2, ...), with a copy of the
config, the sample, run.json and timing.csv beside the results of the five stages.

    runs/<set>/set.json, samples.csv
    runs/<set>/<run>/config.yaml, samples.csv, run.json, timing.csv, patches/, pairs.csv, ...

run.json records when the run was made, from which commit, the fingerprint of everything stage 3 depends on, and every
invocation of every stage (start, end, seconds, workers, jobs, errors). timing.csv has one row per job of stages 3-5:
its start, end, seconds and result, and for stage 4 the tokens and cost of the agent run.
"""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from patchdifftest.common import MODULE, PATCHES, ROOT, Config, read_csv, write_csv

TIMING = ["stage", "instance_id", "item", "start", "end", "seconds", "status", "api_calls", "prompt_tokens",
          "cached_tokens", "completion_tokens", "reasoning_tokens", "cost"]  # fmt: skip
STAGE3_CODE = ["common.py", "normalize.py", "static.py", "traces.py", "box.py", "stage1_prepare.py", "stage2_static.py",
               "stage3_baseline.py", "container/dt_plugin.py", "container/dt_trace.py"]  # fmt: skip
STAGE3_FILES = ["benchmark", "devsuite", "benchmark.csv", "roles.csv", "targets.csv", "developer_differences.csv",
                "benchmark_tests.csv"]  # fmt: skip
ROW_FIELDS = ["repo", "base_commit", "docker_image", "patch", "test_patch", "rebuild_cmds", "test_cmds", "FAIL_TO_PASS",
              "PASS_TO_PASS"]  # fmt: skip
LOCK = threading.Lock()


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def relative(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def set_name(ids: list[str]) -> str:
    return f"sample{len(ids)}_{digest(sorted(ids))[:6]}"


def set_folder(cfg: Config) -> Path:
    return cfg.output / set_name(cfg.instances.read_text().split())


def run_names(folder: Path) -> list[str]:
    """Runs of a set, oldest first: dry-run, then run_1, run_2, ..."""
    names = [p.name for p in folder.iterdir() if (p / "run.json").exists()] if folder.is_dir() else []
    return sorted(names, key=lambda n: (n != "dry-run", int(m.group(1)) if (m := re.fullmatch(r"run_(\d+)", n)) else 0, n))


def stage3_fingerprint(cfg: Config) -> str:
    """Everything stage 3 depends on: tasks and their dataset fields, the agents' patches and normalization, the seed,
    target limits and container settings. Runs with the same fingerprint get the same stage 3 results."""
    ids, rows = sorted(cfg.instances.read_text().split()), cfg.rows()
    agents = {}
    for name, a in cfg.agents.items():
        preds = json.loads(a["preds"].read_text())
        agents[name] = dict(repair_context=a["repair_context"], drop_test_patch_files=a["drop_test_patch_files"],
                            patches={i: (preds.get(i) or {}).get("model_patch") or "" for i in ids})  # fmt: skip
    return digest(dict(ids=ids, rows={i: {k: rows[i][k] for k in ROW_FIELDS} for i in ids}, agents=agents,
                       seed=cfg.seed, max_targets=cfg.max_targets, docker=cfg.docker,
                       max_entry_points_per_function=cfg.max_entry_points_per_function))  # fmt: skip


def stage3_code() -> str:
    return digest({f: (MODULE / "patchdifftest" / f).read_text() for f in STAGE3_CODE})


def commit() -> str:
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip()


def write_samples(cfg: Config, path: Path) -> None:
    """samples.csv: one row per task with its dataset facts, and the columns of the sampling table when there is one,
    prefixed with sampling_ (its outcome class comes from the earlier evaluation, not from stage 3)."""
    rows, table = cfg.rows(), {}
    if cfg.samples_table and cfg.samples_table.exists():
        table = {r["task_id"]: r for r in read_csv(cfg.samples_table)}
    extra = [c for c in next(iter(table.values()), {}) if c not in ("task_id", "repo")]
    out = [dict(instance_id=i, repo=r["repo"], base_commit=r["base_commit"], fail_to_pass=len(r["FAIL_TO_PASS"]),
                pass_to_pass=len(r["PASS_TO_PASS"]), **{f"sampling_{c}": table.get(i, {}).get(c, "") for c in extra})
           for i, r in sorted(rows.items())]  # fmt: skip
    write_csv(path, out, ["instance_id", "repo", "base_commit", "fail_to_pass", "pass_to_pass", *(f"sampling_{c}" for c in extra)])


def stage3_complete(folder: Path, ids: list[str]) -> bool:
    return (folder / "roles.csv").exists() and all(
        (folder / "benchmark" / i / f"{p}.json").exists() for i in ids for p in PATCHES) and all(
        (folder / "devsuite" / i / v / "meta.json").exists() for i in ids for v in ("base", *PATCHES))  # fmt: skip


def new_run(config: Path, reuse_baseline: bool | None = None) -> Path:
    """Makes the next run folder of the config's sample set. When an earlier run of the set has a finished stage 3 with
    the same fingerprint, asks on a terminal whether to reuse it (reuse_baseline answers without asking)."""
    cfg = Config.load(config)
    folder, ids = set_folder(cfg), sorted(cfg.instances.read_text().split())
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "set.json").exists():
        (folder / "set.json").write_text(json.dumps(dict(set=folder.name, tasks=len(ids), created=now(),
                                                         instances=relative(cfg.instances), ids=ids), indent=2))  # fmt: skip
        write_samples(cfg, folder / "samples.csv")
    names = run_names(folder)
    numbers = [int(m.group(1)) for n in names if (m := re.fullmatch(r"run_(\d+)", n))]
    run = folder / f"run_{max(numbers, default=0) + 1}"
    fingerprint, code = stage3_fingerprint(cfg), stage3_code()
    earlier = [n for n in reversed(names) if json.loads((folder / n / "run.json").read_text()).get("stage3_fingerprint") == fingerprint
               and stage3_complete(folder / n, ids)]  # fmt: skip
    reused = None
    if earlier:
        source = folder / earlier[0]
        note = "" if json.loads((source / "run.json").read_text()).get("stage3_code") == code else (
            "\nWarning: the stage 3 code has changed since then; its results may differ from a new run.")
        if reuse_baseline is None and sys.stdin.isatty():
            import typer

            question = f"Stage 3 of {source.name} used the same tasks, patches, dataset and settings.{note}\nReuse its stage 3 results for {run.name}?"  # fmt: skip
            reuse_baseline = typer.confirm(question, default=False)
        reused = source.name if reuse_baseline else None
    run.mkdir()
    shutil.copy(config, run / "config.yaml")
    shutil.copy(folder / "samples.csv", run / "samples.csv")
    (run / "instances.txt").write_text("".join(i + "\n" for i in ids))
    info = dict(set=folder.name, run=run.name, created=now(), commit=commit(), config=relative(config.resolve()),
                model=cfg.agent["model"], stage3_fingerprint=fingerprint, stage3_code=code, stage3_reused_from=reused, stages={})  # fmt: skip
    (run / "run.json").write_text(json.dumps(info, indent=2))
    if reused:
        for name in STAGE3_FILES:
            src = folder / reused / name
            if src.is_dir():
                shutil.copytree(src, run / name)
            elif src.exists():
                shutil.copy(src, run / name)
    print(f"new run {relative(run)}" + (f" (stage 3 reused from {reused})" if reused else ""))
    return run


def open_run(config: Path, only: list[str] | None = None, run: str | None = None) -> Config:
    """The Config of a run: its own copies of the config and the task list. The run is the latest of the config's
    sample set unless `run` names one of that set (run_2) or of another set (sample30_3f9a1c/run_2)."""
    base = Config.load(config)
    folder = base.output / run.split("/")[0] if run and "/" in run else set_folder(base)
    run = run.split("/")[-1] if run else None
    names = run_names(folder)
    if run and run not in names or not names:
        raise SystemExit(f"no run {run or ''} in {folder}; start one with `run.py new`")
    path = folder / (run or names[-1])
    cfg = Config.load(path / "config.yaml", only)
    cfg.output, cfg.instances = path, path / "instances.txt"
    return cfg


def update_info(cfg: Config, change) -> None:
    with LOCK:
        path = cfg.out("run.json")
        info = json.loads(path.read_text())
        change(info)
        path.write_text(json.dumps(info, indent=2))


@contextmanager
def stage(cfg: Config, number: str, **info):
    """Records one invocation of a stage in run.json; the stage may add counts to the yielded dict."""
    start, info = time.time(), dict(start=now(), only=cfg.only, **info)
    status = "interrupted"
    try:
        yield info
        status = "finished"
    finally:
        info |= dict(end=now(), seconds=round(time.time() - start), status=status)
        update_info(cfg, lambda r: r["stages"].setdefault(number, []).append(info))


def record_job(cfg: Config, row: dict) -> None:
    """Adds or replaces the row of one job (stage, instance_id, item) in timing.csv."""
    with LOCK:
        path = cfg.out("timing.csv")
        rows = read_csv(path) if path.exists() else []
        key = (row["stage"], row["instance_id"], row["item"])
        rows = [r for r in rows if (r["stage"], r["instance_id"], r["item"]) != key] + [row]
        rows.sort(key=lambda r: (r["stage"], r["instance_id"], r["item"]))
        write_csv(path, rows, TIMING)

