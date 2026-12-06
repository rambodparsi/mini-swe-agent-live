import json
import os
import random
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from minilab.core.full_run import app
from minilab.tests.test_core import SUBMIT, text_outputs

FAKE_EVALUATOR = """
import argparse, json, os, pathlib, time
p = argparse.ArgumentParser()
for a in ["--dataset", "--split", "--platform", "--patch_dir", "--output_dir", "--workers", "--overwrite"]:
    p.add_argument(a)
p.add_argument("--instance_ids", nargs="+")
p.add_argument("--remove-image", action="store_true")
args = p.parse_args()
for task in args.instance_ids:
    out = pathlib.Path(args.output_dir) / task
    out.mkdir(parents=True, exist_ok=True)
    n = int(task.split("-")[-1])
    if args.patch_dir == "gold" and n == 1 and os.environ.get("FAKE_GOLD_HANGS"):
        time.sleep(600)
    if args.patch_dir != "gold" and n == 1 and os.environ.get("FAKE_AGENT_HANGS"):
        time.sleep(600)
    (out / "report.json").write_text(json.dumps({"resolved": n % 4 != 3 if args.patch_dir == "gold" else n % 2 == 0}))
"""


def setup(tmp_path, monkeypatch, n=8):
    (tmp_path / "data" / "data").mkdir(parents=True)
    rows = [
        {
            "instance_id": f"repo__x-{i}",
            "problem_statement": "Fix it",
            "docker_image": f"img/x-{i}",
            "patch": f"gold fix {i}",
        }
        for i in range(n)
    ]
    (tmp_path / "data" / "data" / "lite-00000-of-00001.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (tmp_path / "ev" / "evaluation").mkdir(parents=True)
    (tmp_path / "ev" / "evaluation" / "__init__.py").write_text("")
    (tmp_path / "ev" / "evaluation" / "evaluation.py").write_text(FAKE_EVALUATOR)
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "docker").write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/docker.log\n')
    (tmp_path / "bin" / "docker").chmod(0o755)
    (tmp_path / "work").mkdir()
    config = {
        "environment": {"environment_class": "local", "cwd": str(tmp_path / "work")},
        "model": {
            "model_class": "minisweagent.models.test_models.DeterministicModel",
            "model_name": "deterministic",
            "outputs": text_outputs(["echo hi"], [SUBMIT]),
        },
    }
    (tmp_path / "test.yaml").write_text(yaml.safe_dump(config))
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}:{os.environ['PATH']}")
    monkeypatch.chdir(tmp_path)
    return [r["instance_id"] for r in rows]


def test_full_run_in_batches(tmp_path, monkeypatch):
    tasks = setup(tmp_path, monkeypatch)
    cli = CliRunner()
    start = ["start", "fr1", "-c", "swebench.yaml", "-c", "test.yaml", "--subset", str(tmp_path / "data")]
    start += ["--split", "lite", "--first", "2", "-w", "2", "--eval-dir", "ev", "--eval-python", sys.executable]
    result = cli.invoke(app, start, input="2\n3\nq\n")
    assert result.exit_code == 0, result.output
    folder = tmp_path / "runs" / "full_runs" / "fr1"
    manifest = json.loads((folder / "full_run.json").read_text())
    order = sorted(tasks)
    random.Random(42).shuffle(order)
    assert manifest["order"] == order
    assert [b["tasks"] for b in manifest["batches"]] == [order[:2], order[2:5]]
    assert all(b["finished"] and b["cost"] > 0 for b in manifest["batches"])
    assert set(json.loads((folder / "preds.json").read_text())) == set(order[:5])
    assert sorted(p.parent.name for p in (folder / "eval").glob("*/report.json")) == sorted(order[:5])
    removed = [line for line in (tmp_path / "docker.log").read_text().splitlines() if line.startswith("rmi")]
    assert sorted(removed) == sorted(f"rmi -f img/{t[6:]}" for t in order[:5])
    assert sorted(p.parent.name for p in (folder / "eval_gold").glob("*/report.json")) == sorted(order[:5])
    assert "continue fr1" in result.output

    assert cli.invoke(app, start).exit_code != 0  # name taken
    assert cli.invoke(app, ["continue", "nope"]).exit_code != 0
    result = cli.invoke(app, ["continue", "fr1", "--next", "10", "-w", "2"])
    assert result.exit_code == 0, result.output
    assert len(json.loads((folder / "preds.json").read_text())) == len(tasks)
    listing = cli.invoke(app, ["list"]).output
    assert f"{len(tasks)}/{len(tasks)} done, 0 left" in listing
    assert "resolved 4/8 (50%) · gold passes 6 (fails 2, timeout 0, unknown 0) → resolved 4/6 (67%) of those" in listing
    report = (folder / "summary.md").read_text()
    assert "| **Resolved among tasks whose gold patch passes** | **4/6 (67%)** |" in report
    assert "| resolved | 4 | 0 | 0 | 0 | 4 |" in report and "| failed | 2 | 2 | 0 | 0 | 4 |" in report
    rows = (folder / "tasks.csv").read_text().splitlines()
    assert rows[0] == "order,instance_id,batch,agent,gold,exit_status,steps,cost" and len(rows) == len(tasks) + 1


def test_unevaluated_tasks_are_evaluated_on_continue(tmp_path, monkeypatch):
    tasks = setup(tmp_path, monkeypatch, n=3)
    cli = CliRunner()
    start = ["start", "fr2", "-c", "swebench.yaml", "-c", "test.yaml", "--subset", str(tmp_path / "data")]
    start += ["--split", "lite", "--first", "3", "--eval-dir", "ev", "--eval-python", sys.executable]
    assert cli.invoke(app, start, input="q\n").exit_code == 0
    folder = tmp_path / "runs" / "full_runs" / "fr2"
    for report in [*(folder / "eval").glob("*/report.json"), *(folder / "eval_gold").glob("*/report.json")]:
        report.unlink()
    assert "unknown 3" in cli.invoke(app, ["list"]).output
    assert cli.invoke(app, ["continue", "fr2", "--next", "1"]).exit_code == 0
    assert len(list((folder / "eval").glob("*/report.json"))) == len(tasks)
    assert len(list((folder / "eval_gold").glob("*/report.json"))) == len(tasks)


def test_large_batches_run_in_chunks(tmp_path, monkeypatch):
    tasks = setup(tmp_path, monkeypatch, n=9)
    cli = CliRunner()
    start = [
        "start",
        "fr3",
        "-c",
        "swebench.yaml",
        "-c",
        "test.yaml",
        "--subset",
        str(tmp_path / "data"),
        "--split",
        "lite",
    ]
    start += ["--first", "1", "--chunk", "3", "--no-gold", "--eval-dir", "ev", "--eval-python", sys.executable]
    result = cli.invoke(app, start, input="3\n")
    assert result.exit_code == 0, result.output
    manifest = json.loads((tmp_path / "runs" / "full_runs" / "fr3" / "full_run.json").read_text())
    assert [len(b["tasks"]) for b in manifest["batches"]] == [1, len(tasks) - 1]
    assert [c["tasks"] for c in manifest["batches"][1]["chunks"]] == [3, 3, 2]
    assert "Chunk 3/3 done (8/8 tasks of this batch)" in result.output
    assert not (tmp_path / "runs" / "full_runs" / "fr3" / "eval_gold").exists()


def test_hanging_evaluation_is_stopped_and_not_retried(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, n=2)
    monkeypatch.setenv("FAKE_GOLD_HANGS", "1")
    cli = CliRunner()
    start = [
        "start",
        "fr4",
        "-c",
        "swebench.yaml",
        "-c",
        "test.yaml",
        "--subset",
        str(tmp_path / "data"),
        "--split",
        "lite",
    ]
    start += ["--first", "2", "--eval-timeout", "0.05", "--eval-dir", "ev", "--eval-python", sys.executable]
    t0 = time.time()
    result = cli.invoke(app, start)
    assert result.exit_code == 0, result.output
    assert time.time() - t0 < 60
    folder = tmp_path / "runs" / "full_runs" / "fr4"
    assert (folder / "eval_gold" / "repo__x-1" / "timeout.json").exists()
    assert "timeout 1, unknown 0" in cli.invoke(app, ["list"]).output
    report = (folder / "summary.md").read_text()
    assert "| resolved | 1 | 0 | 0 | 0 | 1 |" in report and "| failed | 0 | 0 | 1 | 0 | 1 |" in report
    t0 = time.time()
    assert cli.invoke(app, ["continue", "fr4", "--next", "1"]).exit_code == 0
    assert time.time() - t0 < 5  # the timed-out evaluation is not retried


@pytest.mark.parametrize(
    ("hangs", "pattern"), [("FAKE_GOLD_HANGS", "eval_gold"), ("FAKE_AGENT_HANGS", "_preds/repo__x-1")]
)
def test_stopping_the_run_stops_its_evaluations(tmp_path, monkeypatch, hangs, pattern):
    """Ctrl-c during a hanging evaluation (gold, or agent patch with the gold check still to come) leaves no evaluator."""
    setup(tmp_path, monkeypatch, n=2)
    env = {**os.environ, hangs: "1", "MSWEA_SILENT_STARTUP": "1", "PYTHONPATH": str(Path(__file__).parents[2])}
    cmd = [sys.executable, "-m", "minilab.core.full_run", "start", "fr5", "-c", "swebench.yaml", "-c", "test.yaml"]
    cmd += ["--subset", str(tmp_path / "data"), "--split", "lite", "--first", "2"]
    cmd += ["--eval-dir", "ev", "--eval-python", sys.executable]
    run = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def evaluators(match: str = "") -> list[str]:
        out = subprocess.run(
            ["pgrep", "-f", f"evaluation.evaluation.*{tmp_path}.*{match}"], capture_output=True, text=True
        )
        return out.stdout.split()

    for _ in range(300):
        if evaluators(pattern):
            break
        time.sleep(0.1)
    assert evaluators(pattern), "the hanging evaluation did not start"
    time.sleep(1)
    run.send_signal(signal.SIGINT)
    run.wait(timeout=30)
    time.sleep(2)  # an evaluator started during shutdown would show up here
    assert evaluators() == []
