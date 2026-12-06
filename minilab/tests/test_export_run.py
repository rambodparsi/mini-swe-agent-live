import json
import sys

from typer.testing import CliRunner

from minilab.core.full_run import app as full_run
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
    (run / "eval" / tasks[2] / "report.json").unlink()
    (run / "eval" / tasks[2] / "timeout.json").write_text("{}")

    result = cli.invoke(export, [str(run), str(out)])
    assert result.exit_code == 0, result.output
    assert json.loads((out / "preds" / "preds.json").read_text()) == json.loads((run / "preds.json").read_text())
    assert sorted(p.name for p in (out / "trajs").iterdir()) == sorted(f"{t}.traj.json" for t in tasks)
    agent = json.loads((out / "results" / "results.json").read_text())
    assert agent["success_ids"] == ["repo__x-0", "repo__x-4", "repo__x-6"]  # even ids resolve; x-2 timed out
    assert agent["error_ids"] == ["repo__x-2"] and agent["failure"] == 4 and agent["submitted"] == len(tasks)
    gold = json.loads((out / "results" / "gold_results.json").read_text())
    assert gold["failure_ids"] == ["repo__x-3", "repo__x-7"] and gold["success"] == 6
    assert "Resolved among tasks whose gold patch passes | **3/6 (50.0%)**" in (out / "README.md").read_text()
    assert cli.invoke(export, [str(run), str(out)]).exit_code != 0  # never overwrites

    assert cli.invoke(tables, [str(out.parent), "--pair", f"{out.name}:{out.name}"]).exit_code == 0
    assert (
        "| mini-swe-agent_test | **3** (37.5%) | 4 | 0 | 1 | 0 | 8/8 | json |" in (out.parent / "TABLES.md").read_text()
    )
