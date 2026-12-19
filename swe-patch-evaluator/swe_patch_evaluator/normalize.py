"""Patch normalization before evaluation. Every rule only removes or restores lines; it never changes a + or - line."""
import re
from pathlib import PurePosixPath

FILE = re.compile(r"^diff --git a/(\S+) b/(\S+)", re.M)
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


def is_test_file(path: str) -> bool:
    """Stage 1 rule (minilab/difftest/static.py: file_kind == "test")."""
    parts = path.lower().split("/")
    return (
        any(p in {"test", "tests", "testing"} for p in parts[:-1])
        or parts[-1].startswith("test_")
        or parts[-1].endswith("_test.py")
        or PurePosixPath(path).name == "conftest.py"
    )


def split_files(patch: str) -> list[tuple[str, str, str]]:
    """[(a_path, b_path, diff of that file)] for a unified git diff."""
    starts = [m.start() for m in FILE.finditer(patch)] + [len(patch)]
    return [(*FILE.match(patch[s:e]).groups(), patch[s:e]) for s, e in zip(starts, starts[1:])]


def drop_test_files(patch: str, mode: str, test_patch: str) -> tuple[str, list[str]]:
    """mode "overlapping": drop the files that test_patch also changes (what SWE-bench does by resetting them before
    applying test_patch); "all": drop every test file (Stage 1 rule)."""
    test_patch_files = {p for a, b, _ in split_files(test_patch) for p in (a, b)}
    drop = (lambda a, b: a in test_patch_files or b in test_patch_files) if mode == "overlapping" else (
        lambda a, b: is_test_file(a) or is_test_file(b))
    kept, dropped = [], []
    for a, b, diff in split_files(patch):
        (dropped.append(b) if drop(a, b) else kept.append(diff))
    return "".join(kept), dropped


def repair_stripped_context(patch: str) -> tuple[str, int]:
    """Restore blank context lines that a whitespace strip removed from the end of a hunk.

    A hunk whose header declares more old and new lines than it holds, short by the same number on both sides, lost
    trailing context lines. Stripping can only remove whitespace-only lines, so each is restored as a blank context
    line. git apply checks the restored lines against the real file, so a wrong guess fails to apply, never silently.
    Returns the patch and the number of restored lines.
    """
    out, restored, lines, i = [], 0, patch.rstrip("\n").split("\n"), 0
    while i < len(lines):
        m = HUNK.match(lines[i])
        out.append(lines[i])
        i += 1
        if not m:
            continue
        old, new = int(m.group(1) or 1), int(m.group(2) or 1)
        while i < len(lines) and (old > 0 or new > 0) and not lines[i].startswith(("@@", "diff --git")):
            line = lines[i]
            if line.startswith("-"):
                old -= 1
            elif line.startswith("+"):
                new -= 1
            elif not line.startswith("\\"):
                old, new = old - 1, new - 1
            out.append(line)
            i += 1
        if old == new > 0:
            out += [" "] * old
            restored += old
    return "\n".join(out) + "\n" if patch.strip() else patch, restored


def normalize(patch: str, repair: bool, drop_tests: str | bool, test_patch: str) -> tuple[str, dict]:
    """drop_tests: "overlapping", "all" or "none"/false (see drop_test_files)."""
    info = {"restored_context_lines": 0, "dropped_test_files": []}
    if repair and patch.strip():
        patch, info["restored_context_lines"] = repair_stripped_context(patch)
    if drop_tests not in (False, "none") and patch.strip():
        patch, info["dropped_test_files"] = drop_test_files(patch, drop_tests, test_patch)
    return patch, info
