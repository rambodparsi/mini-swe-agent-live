"""Normalization of agent patches (stage 1), as in the evaluation of ami-agent (swe-patch-evaluator). Every rule only
removes or restores lines; it never changes a + or - line."""

import re

from patchdifftest.common import FILE

HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


def split_files(patch: str) -> list[tuple[str, str, str]]:
    starts = [m.start() for m in FILE.finditer(patch)] + [len(patch)]
    return [(*FILE.match(patch[s:e]).groups(), patch[s:e]) for s, e in zip(starts, starts[1:])]


def drop_test_patch_files(patch: str, test_patch: str) -> tuple[str, list[str]]:
    """Drops the files that test_patch also changes (SWE-bench resets them before applying test_patch)."""
    taken = {p for a, b, _ in split_files(test_patch) for p in (a, b)}
    kept, dropped = [], []
    for a, b, diff in split_files(patch):
        (dropped.append(b) if a in taken or b in taken else kept.append(diff))
    return "".join(kept), dropped


def repair_stripped_context(patch: str) -> tuple[str, int]:
    """Restores blank context lines that a whitespace strip removed from the end of a hunk: a hunk whose header
    declares more old and new lines than it holds, short by the same number on both sides. git apply checks the
    restored lines against the file, so a wrong guess fails to apply, never silently."""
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


def normalize(patch: str, test_patch: str, repair_context: bool, drop_test_patch_files_: bool) -> tuple[str, dict]:
    info = {"restored_context_lines": 0, "dropped_files": []}
    if repair_context and patch.strip():
        patch, info["restored_context_lines"] = repair_stripped_context(patch)
    if drop_test_patch_files_ and patch.strip():
        patch, info["dropped_files"] = drop_test_patch_files(patch, test_patch)
    return patch, info
