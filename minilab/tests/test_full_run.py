import json
import random
import sys

import yaml
from typer.testing import CliRunner

from minilab.core.full_run import app
from minilab.tests.test_core import SUBMIT, text_outputs

FAKE_EVALUATOR = """
import argparse, json, pathlib
p = argparse.ArgumentParser()
for a in ["--dataset", "--split", "--platform", "--patch_dir", "--output_dir", "--workers", "--overwrite"]:
    p.add_argument(a)
p.add_argument("--instance_ids", nargs="+")
p.add_argument("--remove-image", action="store_true")
args = p.parse_args()
for task in args.instance_ids:
    out = pathlib.Path(args.output_dir) / task
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps({"resolved": int(task.split("-")[-1]) % 2 == 0}))
"""


def setup(tmp_path, monkeypatch, n=8):
    (tmp_path / "data" / "data").mkdir(parents=True)
    rows = [
        {"instance_id": f"repo__x-{i}", "problem_statement": "Fix it", "docker_image": f"img/x-{i}"} for i in range(n)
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
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}:{__import__('os').environ['PATH']}")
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
    assert sorted((tmp_path / "docker.log").read_text().split("\n")[:-1]) == sorted(
        f"rmi -f img/{t[6:]}" for t in order[:5]
    )
    assert "continue fr1" in result.output

    assert cli.invoke(app, start).exit_code != 0  # name taken
    assert cli.invoke(app, ["continue", "nope"]).exit_code != 0
    result = cli.invoke(app, ["continue", "fr1", "--next", "10", "-w", "2"])
    assert result.exit_code == 0, result.output
    assert len(json.loads((folder / "preds.json").read_text())) == len(tasks)
    listing = cli.invoke(app, ["list"]).output
    assert f"{len(tasks)}/{len(tasks)} done, 0 left" in listing
    assert f"resolved {len(tasks) // 2}/{len(tasks)} evaluated" in listing


def test_unevaluated_tasks_are_evaluated_on_continue(tmp_path, monkeypatch):
    tasks = setup(tmp_path, monkeypatch, n=3)
    cli = CliRunner()
    start = ["start", "fr2", "-c", "swebench.yaml", "-c", "test.yaml", "--subset", str(tmp_path / "data")]
    start += ["--split", "lite", "--first", "3", "--eval-dir", "ev", "--eval-python", sys.executable]
    assert cli.invoke(app, start, input="q\n").exit_code == 0
    folder = tmp_path / "runs" / "full_runs" / "fr2"
    for report in (folder / "eval").glob("*/report.json"):
        report.unlink()
    assert "not evaluated 3" in cli.invoke(app, ["list"]).output
    assert cli.invoke(app, ["continue", "fr2", "--next", "1"]).exit_code == 0
    assert len(list((folder / "eval").glob("*/report.json"))) == len(tasks)
