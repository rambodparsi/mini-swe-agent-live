import json
import os
import threading
import time
from collections import Counter
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import yaml

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE))
from patchdifftest import runs  # noqa: E402
from patchdifftest.display import interleave, run_jobs  # noqa: E402
from patchdifftest.common import MODULE, PATCHES, read_csv, runner, task_runner  # noqa: E402
from patchdifftest.container.dt_validity import check  # noqa: E402
from patchdifftest.marks import marks  # noqa: E402
from patchdifftest.normalize import normalize  # noqa: E402
from patchdifftest.static import changed_functions, identical  # noqa: E402
from patchdifftest.stage3_baseline import exclude_environment_failures, recover_outcomes  # noqa: E402
from patchdifftest.traces import clean, entry_points, instrument, rank_targets  # noqa: E402

BASE = "def f(x):\n    return x\n\n\nclass A:\n    def g(self):\n        return 1\n"
PATCH = """diff --git a/m.py b/m.py
--- a/m.py
+++ b/m.py
@@ -1,2 +1,2 @@
 def f(x):
-    return x
+    return x + 1
"""


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (PATCH, PATCH, True),
        (PATCH, PATCH.replace("x + 1", "x+1  # comment"), True),
        (PATCH, PATCH.replace("    return x + 1", "        return x + 1"), False),
        (PATCH, PATCH.replace("x + 1", "x + 2"), False),
        (PATCH, PATCH.replace("x + 1", "'x  + 1'"), False),
    ],
)
def test_identical_is_type1_with_python_indentation(a, b, expected):
    assert identical(a, b) is expected


def test_changed_functions_and_trace_decorator():
    after = BASE.replace("return x\n", "return x + 1\n", 1)
    assert changed_functions(PATCH, {"m.py": BASE}, {"m.py": after}) == [dict(file="m.py", function="f", change="modified")]
    source, inserted = instrument(BASE, ["f", "A::g"])
    assert inserted == [1, 7] and "    @dt_trace.trace(6, 'g')\n    def g" in source


def test_normalize_repairs_context_and_drops_test_patch_files():
    stripped = PATCH.replace("@@ -1,2 +1,2 @@", "@@ -1,3 +1,3 @@")
    test_patch = "diff --git a/tests/t.py b/tests/t.py\n--- a/tests/t.py\n+++ b/tests/t.py\n"
    patch, info = normalize(stripped + test_patch, test_patch, True, True)
    assert info == {"restored_context_lines": 1, "dropped_files": ["tests/t.py"]} and patch.endswith("+    return x + 1\n \n")


@pytest.mark.parametrize(
    ("cmd", "expected"),
    [
        ('A=1 PYTHONPATH="/x${PYTHONPATH:+:$PYTHONPATH}" pytest -rA', 'A=1 PYTHONPATH="/x${PYTHONPATH:+:$PYTHONPATH}" pytest'),
        ("runuser -u swebench -- pytest -rA", "runuser -u swebench -- pytest"),
        ("hatch run test:unit -rA", "hatch run test:python -m pytest"),
        ("poetry run python -c 'import sys,pytest; sys.exit(pytest.main())' -rA", "poetry run python -m pytest"),
    ],
)
def test_runner_keeps_the_command_text(cmd, expected):
    assert runner(cmd) == expected


def test_validity_rules():
    source = """import requests
from pkg import mod, _helper
from pkg.mod import Parser

def test_a(monkeypatch):
    p = Parser()
    assert p._cache == {}
    assert p._asdict() and self_ok()
    monkeypatch.setattr("requests.get", lambda: 1)
    monkeypatch.setattr(mod, "compute", lambda: 1)
    mod.LIMIT = 3
    import inspect
    inspect.signature(Parser)
    inspect.getsource(Parser)
    open(mod.__file__).read()
"""
    assert [(f["rule"], f["line"]) for f in check(source, ["pkg"])] == [
        ("V1", 2), ("V1", 7), ("V2", 10), ("V2", 11), ("V3", 14), ("V3", 15)]  # fmt: skip


@pytest.mark.parametrize(
    ("detail", "expected"),
    [
        ({"type": "Failed", "message": "Regex pattern did not match."}, ["message-only"]),
        ({"type": "ImportError", "message": "ImportError: cannot import name 'x' from 'pkg.mod'"}, ["missing-API"]),
        ({"type": "AttributeError", "message": "AttributeError: '_io.StringIO' object has no attribute 'buffer'"}, []),
        ({"type": "SystemExit", "message": "SystemExit: 2"}, ["missing-API"]),
        ({"type": "AssertionError", "code": "assert repr(v) == 'V(1)'"}, ["repr-only"]),
        ({"type": "AssertionError", "code": "assert f(2) == 3"}, []),
    ],
)
def test_marks(detail, expected):
    assert marks("passed", {}, "error", detail, ["pkg"]) == expected


def test_entry_points_take_the_shortest_trace():
    stacks = [
        [["/r/tests/test_m.py", 3, "test_x", "f(1)"], ["/r/m.py", 1, "f", None]],
        [["/r/tests/test_m.py", 6, "test_y", "A().g()"], ["/r/m.py", 6, "g", "return f(1)"], ["/r/m.py", 1, "f", None]],
    ]
    found = entry_points(clean(stacks, "/r", {}), lambda p: BASE if p == "m.py" else "def test_x():\n    f(1)\n")
    assert {k: v["length"] for k, v in found.items()} == {("m.py", "f"): 1, ("m.py", "A::g"): 2}


def test_difftest_runs_three_versions(tmp_path):
    """dt_difftest on a two-file repository: base and Patch 1 return x, Patch 2 returns x + 1."""
    repo, store = tmp_path / "repo", tmp_path / "store"
    (repo / "tests").mkdir(parents=True)
    (repo / "m.py").write_text(BASE)
    (repo / "tests" / "conftest.py").write_text("import sys; sys.path.insert(0, '.')\n")
    store.mkdir()
    with tarfile.open(store / "pristine.tar", "w") as tar:
        for f in ("m.py", "tests/conftest.py"):
            tar.add(repo / f, f)
    for version, text in (("base", BASE), ("1", BASE), ("2", BASE.replace("return x\n", "return x + 1\n", 1))):
        (store / "files" / version).mkdir(parents=True)
        (store / "files" / version / "m.py").write_text(text)
    for name in ("dt_difftest.py", "dt_plugin.py", "dt_trace.py", "dt_validity.py"):
        (store / name).write_text((MODULE / "patchdifftest" / "container" / name).read_text())
    config = dict(repo=str(repo), store=str(store), test_dir="tests", runner=f"{sys.executable} -m pytest",
                  timeout=120, files=["m.py"], project=["m"])  # fmt: skip
    (store / "config.json").write_text(json.dumps(config))
    test = tmp_path / "test_diff.py"
    test.write_text("import m\n\ndef test_f():\n    assert m.f(1) == 1\n\ndef test_same():\n    assert m.A().g() == 1\n")
    env = {"DT_STORE": str(store), "PATH": "/usr/bin:/bin"}
    out = subprocess.run([sys.executable, str(store / "dt_difftest.py"), str(test), "--runs", "2", "--json",
                          str(tmp_path / "r.json")], env=env, capture_output=True, text=True)  # fmt: skip
    data = json.loads((tmp_path / "r.json").read_text())
    outcomes = {v: [r["outcomes"]["tests/test_difftest.py::test_f"] for r in runs] for v, runs in data["versions"].items()}
    assert outcomes == {"base": ["passed"] * 2, "1": ["passed"] * 2, "2": ["failed"] * 2}, out.stdout + out.stderr
    assert "1 of 2 tests have a different outcome" in out.stdout and (repo / "m.py").read_text() == BASE
    assert not (repo / "tests" / "test_difftest.py").exists()


def test_rank_targets_spreads_slots_over_changed_functions():
    """csvkit-1274: eight launch_new_instance entry points reach the same changed run; at most 3 per changed function."""
    run, init = ("cli.py", "CSVKitUtility::run"), ("cli.py", "CSVKitUtility::__init__")
    entries = [dict(file="cli.py", function="CSVKitUtility::run", length=1, reaches=run),
               dict(file="cli.py", function="CSVKitUtility::__init__", length=2, reaches=init)]
    entries += [dict(file=f"utilities/{u}.py", function="launch_new_instance", length=2, reaches=run)
                for u in ("csvclean", "csvcut", "csvformat", "csvgrep", "csvjoin", "csvjson", "csvlook", "csvsort")]
    unreached = [dict(file="cli.py", function="helper", length=None, reaches=("cli.py", "helper"))]
    ranked = [(t["file"], t["function"]) for t in rank_targets(entries, unreached, 10, 3)]
    assert ranked == [run, init, ("cli.py", "helper"), ("utilities/csvclean.py", "launch_new_instance"),
                      ("utilities/csvcut.py", "launch_new_instance")]  # fmt: skip


def test_tests_failing_under_gold_are_left_out_of_the_pass_check():
    """conan-17366: test_token_expired fails under gold, ami fails it and an options test, mini only options tests."""
    token, options = "auth_test.py::test_token_expired", "options_test.py::test_warnings"
    results = [dict(patch="gold", applied=True, failed_tests=json.dumps([token])),
               dict(patch="mini", applied=True, failed_tests=json.dumps([options])),
               dict(patch="ami", applied=True, failed_tests=json.dumps([token]))]  # fmt: skip
    out = {r["patch"]: (r["passed"], json.loads(r["failed_tests"])) for r in exclude_environment_failures(results)}
    assert out == {"gold": (True, []), "mini": (False, [options]), "ami": (True, [])}


def test_task_runner_skips_a_command_that_runs_no_tests():
    cmds = ["cat ./scripts/test.sh", "poetry run pytest -n auto -rA tests"]
    assert (task_runner(cmds), task_runner(["pytest -rA"])) == ("poetry run pytest", "pytest")


def toy_config(tmp_path: Path) -> Path:
    """A config of two tasks with a tiny dataset and prediction files, writing its runs under tmp_path/runs."""
    rows = [dict(instance_id=i, repo="o/r", base_commit="abc", docker_image="img", patch="p", test_patch="t",
                 rebuild_cmds=[], test_cmds=["pytest -rA"], FAIL_TO_PASS=["a"], PASS_TO_PASS=[]) for i in ("t1", "t2")]  # fmt: skip
    (tmp_path / "data.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (tmp_path / "ids.txt").write_text("t2\nt1\n")
    (tmp_path / "preds.json").write_text(json.dumps({"t1": {"model_patch": "x"}}))
    raw = yaml.safe_load((MODULE / "config.yaml").read_text())
    raw |= dict(dataset=str(tmp_path / "data.jsonl"), instances=str(tmp_path / "ids.txt"), output=str(tmp_path / "runs"),
                samples_table=None, agents={n: dict(preds=str(tmp_path / "preds.json"), repair_context=True,
                                                    drop_test_patch_files=True) for n in ("mini", "ami")})  # fmt: skip
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(raw))
    return tmp_path / "config.yaml"


def test_runs_are_numbered_per_sample_set_and_reuse_stage3_only_when_asked(tmp_path):
    config = toy_config(tmp_path)
    first = runs.new_run(config, reuse_baseline=None)
    assert (first.name, first.parent.name) == ("run_1", "sample2_" + runs.digest(["t1", "t2"])[:6])
    assert (first / "instances.txt").read_text().split() == ["t1", "t2"]
    assert [r["instance_id"] for r in read_csv(first / "samples.csv")] == ["t1", "t2"]
    for i in ("t1", "t2"):  # a finished stage 3
        for p in PATCHES:
            (first / "benchmark" / i).mkdir(parents=True, exist_ok=True)
            (first / "benchmark" / i / f"{p}.json").write_text("{}")
        for v in ("base", *PATCHES):
            (first / "devsuite" / i / v).mkdir(parents=True)
            (first / "devsuite" / i / v / "meta.json").write_text("{}")
    (first / "roles.csv").write_text("instance_id\n")
    second, third = runs.new_run(config, reuse_baseline=False), runs.new_run(config, reuse_baseline=True)
    info = [json.loads((r / "run.json").read_text()) for r in (first, second, third)]
    assert [i["run"] for i in info] == ["run_1", "run_2", "run_3"]
    assert [i["stage3_reused_from"] for i in info] == [None, None, "run_1"]
    assert (third / "roles.csv").exists() and not (second / "roles.csv").exists()
    assert runs.open_run(config).output == third and runs.open_run(config, run="run_1").output == first
    assert runs.run_names(first.parent) == ["run_1", "run_2", "run_3"]


def test_stage_and_job_records(tmp_path):
    cfg = runs.open_run(runs.new_run(toy_config(tmp_path)).parent.parent.parent / "config.yaml")
    with runs.stage(cfg, "3") as info:
        info["jobs"] = 2
    for status in ("failed", "passed"):  # a rerun replaces the job's row
        runs.record_job(cfg, dict(stage="3", instance_id="t1", item="benchmark gold", seconds=5, status=status))
    stages = json.loads(cfg.out("run.json").read_text())["stages"]
    assert (stages["3"][0]["jobs"], stages["3"][0]["status"]) == (2, "finished")
    assert [r["status"] for r in read_csv(cfg.out("timing.csv"))] == ["passed"]


def test_outcomes_of_a_killed_suite_are_recovered_test_by_test(tmp_path):
    plugin_dir = MODULE / "patchdifftest" / "container"
    (tmp_path / "test_x.py").write_text("import os, signal\n\ndef test_a():\n    assert 1\n\ndef test_b():\n    assert 0\n\n"
                                        "def test_c():\n    os.kill(os.getpid(), signal.SIGKILL)\n")  # fmt: skip
    env = dict(os.environ, DT_OUT=str(tmp_path), PYTEST_PLUGINS="dt_plugin", PYTHONPATH=str(plugin_dir))
    subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "test_x.py"], cwd=tmp_path, env=env,
                   capture_output=True)  # fmt: skip
    assert not (tmp_path / "outcomes.json").exists()
    assert recover_outcomes(tmp_path) is True and not (tmp_path / "outcomes.partial.jsonl").exists()
    assert json.loads((tmp_path / "outcomes.json").read_text()) == {"test_x.py::test_a": "passed", "test_x.py::test_b": "failed"}
    assert list(json.loads((tmp_path / "details.json").read_text())) == ["test_x.py::test_b"]


def test_jobs_of_one_task_are_spread_round_robin():
    jobs = [("a", 1), ("a", 2), ("a", 3), ("b", 1), ("c", 1), ("c", 2)]
    assert interleave(jobs) == [("a", 1), ("b", 1), ("c", 1), ("a", 2), ("c", 2), ("a", 3)]


def test_a_hung_test_errors_at_the_per_test_limit(tmp_path):
    (tmp_path / "test_y.py").write_text("import time\n\ndef test_hang():\n    time.sleep(60)\n\ndef test_ok():\n    assert 1\n")
    env = dict(os.environ, DT_OUT=str(tmp_path), PYTEST_PLUGINS="dt_plugin", DT_TEST_TIMEOUT="1",
               PYTHONPATH=str(MODULE / "patchdifftest" / "container"))  # fmt: skip
    start = time.time()
    subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "test_y.py"], cwd=tmp_path, env=env,
                   capture_output=True)  # fmt: skip
    assert time.time() - start < 30
    assert json.loads((tmp_path / "outcomes.json").read_text()) == {"test_y.py::test_hang": "error", "test_y.py::test_ok": "passed"}
    assert json.loads((tmp_path / "details.json").read_text())["test_y.py::test_hang"]["type"] == "TimeoutError"


def test_at_most_two_jobs_of_a_task_run_at_once(tmp_path):
    cfg = runs.open_run(runs.new_run(toy_config(tmp_path)).parent.parent.parent / "config.yaml")
    running, most, lock = Counter(), Counter(), threading.Lock()

    def job(task):
        def fn():
            with lock:
                running[task] += 1
                most[task] = max(most[task], running[task])
            time.sleep(0.05)
            with lock:
                running[task] -= 1
            return "done"
        return fn

    counts = run_jobs(cfg, "3", [(t, str(i), job(t)) for t in ("a", "b") for i in range(5)], workers=6, skipped=0)
    assert (counts["jobs"], counts["errors"], dict(most)) == (10, 0, {"a": 2, "b": 2})
    assert len(read_csv(cfg.out("timing.csv"))) == 10
