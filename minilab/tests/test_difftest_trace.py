import gzip
import json
import os
import subprocess
import sys
import textwrap

import pytest

from minilab.difftest.harness import pair_result, runner
from minilab.difftest.patchdiff_prompts import get_user
from minilab.difftest.trace import (
    HELPERS_DIR,
    changed_lines,
    clean_traces,
    full_name,
    generated_test_dir,
    instrument,
    limit_test_files,
    modified_functions,
    outline,
    public_apis,
    short_public_apis,
    slice_patch,
    slim_files,
)

CORE = textwrap.dedent("""\
    import asyncio


    def helper(x):
        return x + 1


    def api(x):
        y = x * 2
        return helper(y)


    class Outer:
        class Inner:
            @staticmethod
            def method(x):
                def nested():
                    return x

                return helper(nested())

        async def run(self, x):
            await asyncio.sleep(0)
            return helper(x)
    """)
TEST = textwrap.dedent("""\
    import asyncio

    from pkg.core import Outer, api


    def test_api():
        assert api(1) == 3


    def test_method():
        assert Outer.Inner.method(4) == 5


    def test_async():
        assert asyncio.run(Outer().run(1)) == 2


    def test_fails():
        assert api(0) == 99
    """)
DIFF = textwrap.dedent("""\
    diff --git a/pkg/core.py b/pkg/core.py
    --- a/pkg/core.py
    +++ b/pkg/core.py
    @@ -3,5 +3,5 @@ import asyncio

     def helper(x):
    -    return x
    +    return x + 1


    """)


def test_outline_names_and_ranges():
    funcs, classes = outline(CORE)
    assert [(f[0], f[1], f[2], f[3]) for f in funcs] == [
        ("helper", 4, 5, 4),
        ("api", 8, 10, 8),
        ("Outer.Inner::method", 15, 20, 16),
        ("Outer::run", 22, 24, 22),
    ]
    assert funcs[2][4] == {"method", "nested"}
    assert classes == [("Outer", 13, 24)]
    assert outline("def broken(:\n")[0] == []


def test_changed_lines_and_modified_functions():
    assert changed_lines(DIFF) == {5}
    funcs = modified_functions(DIFF, lambda p: CORE)
    assert [f[0] for f in funcs["pkg/core.py"]] == ["helper"]
    assert modified_functions(DIFF.replace("core.py", "core.txt"), lambda p: CORE) == {}


@pytest.mark.parametrize(
    ("line", "name", "expected"),
    [(18, "method", "Outer.Inner::method"), (17, "nested", "nested"), (9, "api", "api"), (1, "missing", "missing")],
)
def test_full_name(line, name, expected):
    assert full_name(CORE, line, name) == expected


def test_traces_from_a_real_pytest_run(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "pkg" / "__init__.py").write_text("")
    (tmp_path / "tests" / "test_core.py").write_text(TEST)
    funcs = {"pkg/core.py": [f for f in outline(CORE)[0] if f[0] in ("helper", "Outer::run")]}
    source, inserted = instrument(CORE, funcs["pkg/core.py"])
    assert inserted == [4, 23]
    (tmp_path / "pkg" / "core.py").write_text(source)
    out = tmp_path / "out"
    out.mkdir()
    env = os.environ | dict(DT_OUT=str(out), PYTEST_PLUGINS="dt_plugin", PYTHONPATH=f"{HELPERS_DIR}:{tmp_path}")
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=tmp_path, env=env)
    assert json.loads((out / "outcomes.json").read_text()) == {
        "tests/test_core.py::test_api": "passed",
        "tests/test_core.py::test_async": "passed",
        "tests/test_core.py::test_fails": "failed",
        "tests/test_core.py::test_method": "passed",
    }
    assert any(str(tmp_path / "pkg" / "core.py") in f.read_text().split() for f in out.glob("modules.*"))
    raw = [json.loads(x) for f in out.glob("traces.*.jsonl") for x in f.read_text().splitlines()]
    traces = clean_traces(raw, str(tmp_path), {str(tmp_path / "pkg" / "core.py"): inserted})
    by_test = {t[0][2]: t for t in traces}
    assert by_test["test_api"] == [
        ["tests/test_core.py", 7, "test_api", "assert api(1) == 3"],
        ["pkg/core.py", 10, "api", "return helper(y)"],
        ["pkg/core.py", 4, "helper", None],
    ]
    assert by_test["test_method"][1:] == [
        ["pkg/core.py", 20, "method", "return helper(nested())"],
        ["pkg/core.py", 4, "helper", None],
    ]
    assert ["pkg/core.py", 22, "run", None] in [t[-1] for t in traces if t[0][2] == "test_async"]
    assert len([t for t in traces if t[0][2] == "test_api"]) == 1  # test_fails takes another line: its own trace
    read = lambda p: (tmp_path / p).read_text() if p != "pkg/core.py" else CORE  # noqa: E731
    api2test, api2relevant, api2trace = public_apis(traces, read)
    assert api2test[("pkg/core.py", "api")] == {
        ("tests/test_core.py", "test_api"): {(7, "assert api(1) == 3")},
        ("tests/test_core.py", "test_fails"): {(19, "assert api(0) == 99")},
    }
    assert api2relevant[("pkg/core.py", "Outer.Inner::method")] == {("pkg/core.py", "helper")}
    assert api2trace[("pkg/core.py", "api")].splitlines()[2:4] == [
        "File pkg/core.py, line 10, in api",
        "return helper(y)",
    ]
    assert short_public_apis(api2trace, {}, 3) == [
        ("pkg/core.py", n) for n in ("Outer.Inner::method", "Outer::run", "api")
    ]
    assert short_public_apis({"x": "1\n2\n3"}, {"x": "1", "y": "1\n2"}, 2) == ["x", "y"]
    assert gzip.decompress(gzip.compress(json.dumps(traces).encode())) == json.dumps(traces).encode()


def test_slim_files_keeps_targets_and_marks_calls():
    read = {"pkg/core.py": CORE, "tests/test_core.py": TEST}.get
    code = slim_files(read, {"pkg/core.py": {"helper"}}, {("pkg/core.py", "Outer::run")}, ("pkg/core.py", "Outer::run"))
    assert "def helper" in code["pkg/core.py"] and "async def run" in code["pkg/core.py"]
    assert "def api" not in code["pkg/core.py"] and "def method" not in code["pkg/core.py"]
    assert "" not in code["pkg/core.py"].splitlines()
    calls = {("tests/test_core.py", "test_api"): {(7, "assert api(1) == 3")}}
    tests = slim_files(read, {}, set(calls), ("pkg/core.py", "api"), callsites=calls)["tests/test_core.py"]
    assert "    assert api(1) == 3 # calling api" in tests.splitlines()
    assert "test_method" not in tests


def test_limit_test_files_slice_patch_and_prompt():
    files = {"a.py": "x" * 30, "b.py": "x" * 10, "c.py": "x" * 20, "d.py": "x"}
    assert set(limit_test_files(files, "File a.py, line 1, in f\n", None)) == {"b.py", "c.py", "d.py"}
    two = DIFF + DIFF.replace("pkg/core.py", "pkg/other.py")
    assert slice_patch(two, {"pkg/other.py"}) == DIFF.replace("pkg/core.py", "pkg/other.py")
    assert slice_patch(two, set()) == two
    prompt = get_user("T", "P1", "P2", None, [("a.py", "f")], "t1", "t2")
    assert "Functions you should test with:\n\na.py - f\n" in prompt
    assert "after applying patch 1: \nt1\n" in prompt and "in the example test file" not in prompt


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("pytest -rA", "pytest"),
        ("pdm run pytest -rA", "pdm run pytest"),
        ('pytest --cov-report xml:coverage.xml --cov="haystack" -m "not integration" -rA', "pytest"),
        ('python3 devscripts/run_tests.py --pytest-args="-rA"', "python3 -m pytest"),
    ],
)
def test_runner(command, expected):
    assert runner(command) == expected


def test_pair_result_and_test_dir():
    assert pair_result(None) == "error"
    assert pair_result({"patch1": {"t.py": "error"}, "patch2": {"t.py": "error"}, "differing": []}) == "error"
    assert (
        pair_result({"patch1": {"t.py": "error"}, "patch2": {"t.py::a": "passed"}, "differing": ["t.py"]}) == "differs"
    )
    assert pair_result({"patch1": {"t.py::a": "passed"}, "patch2": {"t.py::a": "passed"}, "differing": []}) == "same"
    stacks = [
        [["tests/unit/test_a.py", 1, "f", None]],
        [["tests/unit/test_b.py", 1, "f", None]],
        [["tests/c.py", 1, "f", None]],
    ]
    assert generated_test_dir(stacks, ["tests/test_x.py::t"]) == "tests/unit"
    assert (
        generated_test_dir([], ["test/core/test_x.py::t", "test/core/test_y.py::t", "test/test_z.py::t"]) == "test/core"
    )
    assert generated_test_dir([], []) == "tests"
