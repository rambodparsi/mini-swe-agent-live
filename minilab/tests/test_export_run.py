import json
import sys

import pytest
from typer.testing import CliRunner

from minilab.core.full_run import app as full_run
from minilab.scripts.export_run import SECRET
from minilab.scripts.export_run import app as export
from minilab.scripts.leaderboard_tables import app as tables
from minilab.tests.test_full_run import setup


def test_export_matches_the_leaderboard_layout(tmp_path, monkeypatch):
    tasks = setup(tmp_path, monkeypatch, n=8)
    cli = CliRunner()
    start = [
        "start",
        "fr",
        "-c",
        "swebench.yaml",
        "-c",
        "test.yaml",
        "--subset",
        str(tmp_path / "data"),
        "--split",
        "lite",
    ]
    assert (
        cli.invoke(full_run, start + ["--first", "8", "--eval-dir", "ev", "--eval-python", sys.executable]).exit_code
        == 0
    )
    run, out = tmp_path / "runs" / "full_runs" / "fr", tmp_path / "agent_runs" / "mini-swe-agent_test"
    gold_dir = out.parent / "gold_patch"
    (run / "eval" / tasks[2] / "report.json").unlink()
    (run / "eval" / tasks[2] / "timeout.json").write_text("{}")

    result = cli.invoke(export, [str(run), str(out)])
    assert result.exit_code == 0, result.output
    assert json.loads((out / "preds" / "preds.json").read_text()) == json.loads((run / "preds.json").read_text())
    assert sorted(p.name for p in (out / "trajs").iterdir()) == sorted(f"{t}.traj.json" for t in tasks)
    assert sorted(p.name for p in (out / "results").iterdir()) == ["results.json"]
    agent = json.loads((out / "results" / "results.json").read_text())
    assert agent["success_ids"] == ["repo__x-0", "repo__x-4", "repo__x-6"]  # even ids resolve; x-2 timed out
    assert agent["error_ids"] == ["repo__x-2"] and agent["failure"] == 4 and agent["submitted"] == len(tasks)
    assert "Resolved among tasks whose gold patch passes | **3/6 (50.0%)**" in (out / "README.md").read_text()

    gold = json.loads((gold_dir / "results" / "results.json").read_text())
    assert gold["failure_ids"] == ["repo__x-3", "repo__x-7"] and gold["success"] == 6
    gold_preds = json.loads((gold_dir / "preds" / "preds.json").read_text())
    assert gold_preds["repo__x-5"] == {
        "instance_id": "repo__x-5",
        "model_name_or_path": "gold",
        "model_patch": "gold fix 5",
    }
    assert not (gold_dir / "trajs").exists()
    assert "| Gold patch passes | **6/8** |" in (gold_dir / "README.md").read_text()
    assert cli.invoke(export, [str(run), str(out)]).exit_code != 0  # never overwrites

    assert cli.invoke(tables, [str(out.parent), "--pair", f"{out.name}:gold_patch"]).exit_code == 0
    page = (out.parent / "TABLES.md").read_text()
    assert "| gold_patch | **6** (75.0%) | 2 | 0 | 0 | 0 | 0/8 |  |" in page
    assert "| mini-swe-agent_test | **3** (37.5%) | 4 | 0 | 1 | 0 | 8/8 | json |" in page


@pytest.mark.parametrize(
    ("text", "is_key"),
    [
        ("OPENAI_API_KEY=sk-" + "A1b2C3d4" * 6, True),
        ('"sk-proj-' + "Xy9_" * 20 + '"', True),
        ("arn:aws:ecs:us-east-1:123:task-definition-my-service-template-v2", False),
        ("ebs-disk-encryption-configuration-enabled-true", False),
        ("sk-short", False),
    ],
)
def test_secret_check_flags_keys_not_words(text, is_key):
    assert bool(SECRET.search(text)) == is_key
