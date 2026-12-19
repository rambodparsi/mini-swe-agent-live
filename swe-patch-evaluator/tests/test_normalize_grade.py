import pytest

from swe_patch_evaluator.grade import grade, parse_pytest, reason
from swe_patch_evaluator.normalize import normalize, repair_stripped_context

SRC = """diff --git a/pkg/spa.py b/pkg/spa.py
--- a/pkg/spa.py
+++ b/pkg/spa.py
@@ -1,4 +1,4 @@ def f():
     a = 1
-    return a
+    return a + 1
""" + " \n \n"  # two blank context lines, the kind a whitespace strip removes
TEST = """diff --git a/tests/test_spa.py b/tests/test_spa.py
--- a/tests/test_spa.py
+++ b/tests/test_spa.py
@@ -1,1 +1,2 @@
 import pkg
+x = 1
"""
DATA = """diff --git a/tests/data/case.txt b/tests/data/case.txt
new file mode 100644
--- /dev/null
+++ b/tests/data/case.txt
@@ -0,0 +1 @@
+case
"""


def test_repair_restores_stripped_blank_context():
    stripped = SRC.rstrip() + "\n"
    repaired, n = repair_stripped_context(stripped)
    assert (repaired, n) == (SRC, 2)
    assert repair_stripped_context(SRC) == (SRC, 0)


@pytest.mark.parametrize(
    ("mode", "kept", "dropped"),
    [("overlapping", SRC + DATA, ["tests/test_spa.py"]),
     ("all", SRC, ["tests/test_spa.py", "tests/data/case.txt"]),
     ("none", SRC + TEST + DATA, [])],
)
def test_drop_test_files(mode, kept, dropped):
    assert normalize(SRC + TEST + DATA, False, mode, TEST) == (kept, {"restored_context_lines": 0,
                                                                     "dropped_test_files": dropped})


def test_parse_and_grade_like_swe_bench_live():
    log = "PASSED t.py::a\nFAILED t.py::b - AssertionError\nXFAIL t.py::c\nSKIPPED t.py::d\nERROR t.py::e"
    status = parse_pytest(log)
    assert status == {"t.py::a": "pass", "t.py::b": "fail", "t.py::c": "pass", "t.py::d": "skip", "t.py::e": "fail"}
    assert grade(status, ["t.py::a", "t.py::c"], ["t.py::d"])["resolved"]
    report = grade(status, ["t.py::a", "t.py::x"], [])
    assert not report["resolved"] and report["f2p_missing"] == ["t.py::x"]
    assert reason(report, status, "ok", "ok") == "f2p_fail"
    assert reason(report, status, "corrupt", "ok") == "patch_corrupt"
    assert reason(grade({}, ["a"], []), {}, "ok", "ok") == "no_tests_ran"
