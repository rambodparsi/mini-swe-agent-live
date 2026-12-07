from pathlib import Path

import pandas as pd
import pytest
from typer.testing import CliRunner

from minilab.scripts.sample_tasks import STRATA, allocate, app, checks, stratum

ROOT = Path(__file__).parents[2]


@pytest.mark.parametrize(
    ("sizes", "n", "expected"),
    [
        ((33, 25, 5, 14, 3), 10, [4, 3, 1, 2, 0]),
        ((89, 108, 15, 78, 10), 10, [3, 4, 0, 3, 0]),
        ((1, 1, 1, 1, 1), 5, [1] * 5),
    ],
)
def test_allocate_largest_remainder(sizes, n, expected):
    alloc = allocate(pd.Series(sizes, index=STRATA), n)
    assert list(alloc) == expected and alloc.sum() == n


def test_stratum_and_checks():
    t = pd.DataFrame(dict(type3=["bug fix", "feature request", "refactor/other"], clarity=[0, 2, 1]))
    assert list(stratum(t)) == ["bug fix / clear", "feature request / not clear", "refactoring/other"]
    s = pd.DataFrame(
        dict(
            repo=["a", "b", "a"],
            issue_words=[50, 300, 120],
            has_traceback=[False, True, False],
            month=["m1", "m1", "m1"],
        )
    )
    assert list(checks(s, short=90, long=240).values()) == [False, True, True, True, False]


@pytest.mark.skipif(not (ROOT / "agent_runs").exists(), reason="needs the repository's data")
def test_run_writes_sample(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    result = CliRunner().invoke(app, ["--out", str(tmp_path), "--n", "10", "--seed", "0"])
    assert result.exit_code == 0, result.output
    ids = (tmp_path / "3_sample/sample_instances.txt").read_text().split()
    sample = pd.read_csv(tmp_path / "3_sample/sample.csv")
    assert len(ids) == 10 == len(sample) and sample.repo.is_unique and sample.month.value_counts().max() <= 2
    assert sample.stratum.value_counts().to_dict() == {
        "bug fix / clear": 4,
        "bug fix / not clear": 3,
        "feature request / not clear": 2,
        "feature request / clear": 1,
    }
    for folder in ["1_all_tasks", "2_solved_by_all", "3_sample"]:
        assert (tmp_path / folder / "README.md").exists() and list((tmp_path / folder).glob("*.png"))
    assert pd.read_csv(tmp_path / "3_sample/constraints.csv").holds.all()
