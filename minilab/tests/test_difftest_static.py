import pytest

from minilab.difftest.static import changed_entities, clone_type, entities, file_kind, split_diff, where

CODE = '''
import os
X = 1
class C(Base):
    """doc"""
    y = 2
    def m(self, a):
        tmp = a + 1  # comment
        def inner():
            return tmp
        return inner()
def f(x):
    out = x * 2
    return out
'''


@pytest.mark.parametrize(
    ("other", "expected"),
    [
        (CODE.replace("# comment", "").replace('"""doc"""', ""), "T1"),
        (CODE.replace("out = x * 2", "out = (x *\n        2)"), "T1"),
        (CODE.replace("out = x * 2", "res = x * 2").replace("return out", "return res"), "T2-rename"),
        (CODE.replace("x * 2", "x * 3"), "T2-literal"),
        (CODE.replace("def f(x):", "def f(y):").replace("x * 2", "y * 2"), "T2-literal"),
        (CODE.replace("return out", "return out + 1"), "T3/NC"),
    ],
)
def test_clone_type(other, expected):
    assert clone_type([(CODE, other)]) == expected
    assert clone_type([(CODE, CODE)]) == "T1"


def test_entities_and_changes():
    found, imports = entities(CODE)
    assert sorted(found) == ["<module>", "C.<body>", "C.m", "C.m.<locals>.inner", "f"] and imports == {"import os"}
    changed = changed_entities(found, entities(CODE.replace("return tmp", "return tmp + 1"))[0])
    assert changed == {"C.m.<locals>.inner": "modified"}
    assert changed_entities(found, entities(CODE + "\ndef g():\n    pass\n")[0]) == {"g": "added"}
    assert entities("def broken(:\n") == ({}, set())


def test_file_kind_split_and_where():
    kinds = [
        file_kind(p)
        for p in [
            "src/a.py",
            "tests/t.py",
            "conftest.py",
            "CHANGES/1.rst",
            "releasenotes/notes/x.yaml",
            "package-lock.json",
            "pkg/schema.json",
        ]
    ]
    assert kinds == ["source", "test", "test", "doc", "doc", "doc", "other"]
    diff = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a\n+b\ndiff --git a/y.json b/y.json\n+{}\n"
    assert list(split_diff(diff)) == ["x.py", "y.json"] and split_diff(diff)["y.json"].endswith("+{}\n")
    assert (
        where({"a", "b"}, {"a", "b"}) == ("Same", 1.0)
        and where({"a"}, {"a", "b"}) == ("Overlapping", 0.5)
        and where({"a"}, {"b"}) == ("Disjoint", 0.0)
    )
