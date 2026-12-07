from pathlib import Path

import pandas as pd
import pytest
import yaml
from statsmodels.stats.proportion import proportion_confint
from typer.testing import CliRunner

from minilab.scripts.tasks_agents_analysis import LEVELS, app, markdown
from minilab.tasks_agents.data import changed_lines, jaccard, outcome, python_sources, wilson

ROOT = Path(__file__).parents[2]
PATCH = """diff --git a/pkg/core.py b/pkg/core.py
--- a/pkg/core.py
+++ b/pkg/core.py
@@ -1,2 +1,2 @@
-x = 1
+x = 2
diff --git a/tests/test_core.py b/tests/test_core.py
--- a/tests/test_core.py
+++ b/tests/test_core.py
@@ -1 +1 @@
+assert x == 2
"""


@pytest.mark.parametrize(("k", "n"), [(0, 10), (123, 300), (274, 274), (1, 3)])
def test_wilson_matches_statsmodels(k, n):
    assert wilson(k, n) == pytest.approx(proportion_confint(k, n, method="wilson"), abs=1e-9)


def test_patch_helpers():
    assert changed_lines(PATCH) == {("-", "x = 1"), ("+", "x = 2")}
    assert ("+", "assert x == 2") in changed_lines(PATCH, source_only=False)
    assert jaccard(changed_lines(PATCH), {("+", "x = 2")}) == 0.5
    assert python_sources(["pkg/core.py", "tests/test_core.py", "CHANGES.md"]) == {"pkg/core.py"}
    assert [outcome(True, True, True), outcome(False, True, False), outcome(False, False, True), outcome(False, False, False)] == [
        "resolved", "empty patch", "evaluation error", "patch fails tests"]  # fmt: skip


def test_markdown_links_booleans_and_pipes():
    df = pd.DataFrame(dict(instance_id=["a__b-1"], link=["https://x/pull/1"], ok=[True], note=["a|b"], v=[0.12345]))
    assert markdown(df).splitlines()[2] == "| [a__b-1](https://x/pull/1) | ✓ | a\\|b | 0.12 |"


def test_every_analysis_has_text():
    text = yaml.safe_load((ROOT / "minilab/tasks_agents/analyses.yaml").read_text())
    ids = [aid for _, analyses in LEVELS.values() for aid in analyses]
    assert len(ids) == 34 and set(ids) == set(text["analyses"])
    for aid in ids:
        assert {"folder", "title", "answer", "question", "why", "method", "figures", "tables", "result"} <= set(
            text["analyses"][aid]
        )


@pytest.mark.skipif(not (ROOT / "agent_runs").exists(), reason="needs the repository's data")
def test_run_writes_folder_per_analysis(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    result = CliRunner().invoke(app, ["--out", str(tmp_path), "--only", "1.11", "--only", "2.9", "--only", "3.6"])
    assert result.exit_code == 0, result.output
    for folder in [
        "tasks_analysis/1.11_task_typology",
        "agents_analysis/2.9_termination",
        "tasks_agents_analysis/3.6_effort_scaling",
    ]:
        readme = (tmp_path / folder / "README.md").read_text()
        assert all(
            h in readme
            for h in ["## Question", "## Why this analysis", "## Data and method", "## Result", "**How to read it:**"]
        )
        assert (
            "{{" not in readme and list((tmp_path / folder).glob("*.png")) and list((tmp_path / folder).glob("*.csv"))
        )
    assert (
        "All 300 of 300 mini-SWE-agent runs end with `Submitted`"
        in (tmp_path / "agents_analysis/2.9_termination/README.md").read_text()
    )
