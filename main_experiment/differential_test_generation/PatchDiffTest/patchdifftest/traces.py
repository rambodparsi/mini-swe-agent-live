"""Developer-suite call traces -> targets, example tests and the folder of the generated test.

The rules follow PatchDiff's extractor (Wang, Pradel & Liu, ICSE 2026; github.com/ZJU-CTAG/PatchDiff @0a8ed60,
src/extractor.py), ported with Python's ast in minilab/difftest/trace.py: each function a patch changes gets a trace
decorator; a logged stack is cut to start at the first frame of the last test file; the entry point (target) is the first
non-test function after the test.
"""

import bisect
import json
from collections import Counter, defaultdict
from pathlib import PurePosixPath

from patchdifftest.common import file_kind
from patchdifftest.static import outline

EXAMPLE_LINES = 60


def is_test(path: str) -> bool:
    return path.endswith(".py") and PurePosixPath(path).name != "__init__.py" and file_kind(path) == "test"


def instrument(source: str, functions: list[str]) -> tuple[str, list[int]]:
    """Puts `@dt_trace.trace(start, name)` directly above the `def` line of each named outermost function; returns the
    new source and the line numbers (in the new source) of the inserted lines."""
    defs = {f[3]: f for f in outline(source) if f[0] in functions}
    out, inserted = [], []
    for n, line in enumerate(source.splitlines(keepends=True), 1):
        if n in defs:
            inserted.append(len(out) + 1)
            indent = line[: len(line) - len(line.lstrip())]
            out.append(f"{indent}@dt_trace.trace({defs[n][1]}, {defs[n][0].split('::')[-1]!r})\n")
        out.append(line)
    return "".join(out), inserted


def clean(stacks: list[list], repo: str, inserted: dict[str, list[int]]) -> list[list]:
    """Raw stacks -> trimmed stacks: line numbers of instrumented files mapped back; frames inside the repository, with
    repository-relative paths, from the test function on (the first frame in a test file whose function name starts
    with "test"; else, as in PatchDiff, the first frame of the last test file, which can be a test helper); duplicates
    dropped."""
    out, seen = [], set()
    for *frames, last in stacks:
        frames = [[f, n - bisect.bisect_left(inserted.get(f, []), n), c, ctx] for f, n, c, ctx in frames] + [last]
        rel = [[f[len(repo) + 1 :], *rest] if f.startswith(repo + "/") else None for f, *rest in frames]
        tests = [i for i, r in enumerate(rel) if r and is_test(r[0])]
        if not tests:
            continue
        named = [i for i in tests if rel[i][2].startswith("test")]
        first = named[0] if named else next(i for i, r in enumerate(rel) if r and r[0] == rel[tests[-1]][0])
        stack = [r for r in rel[first:] if r]
        if len(stack) >= 2 and (key := json.dumps(stack)) not in seen:
            seen.add(key)
            out.append(stack)
    return out


def full_name(source: str | None, line: int, name: str) -> str:
    """The outermost function with this short name containing the line, else the nearest one (PatchDiff's
    closest_func_by_name); the name itself when there is none."""
    funcs = [f for f in outline(source) if f[0].split("::")[-1] == name]
    if len(funcs) > 1:
        funcs = [f for f in funcs if f[1] <= line <= f[2]] or sorted(
            funcs, key=lambda f: line - f[2] if line > f[2] else f[1] - line
        )
    return funcs[0][0] if funcs else name


def entry_points(stacks: list[list], read) -> dict[tuple, dict]:
    """{(file, function) of the entry point: {length, trace, test, reaches}} with the shortest stack per entry point.
    Module-level code, lambdas and comprehensions (code names in <>) are not functions: they are skipped.
    length = number of non-test functions in the stack; test = (file, function) of the developer test; reaches =
    (file, function) of the changed function at the end of the stack; trace = the stack as text."""
    found = {}
    for stack in stacks:
        if stack[0][2].startswith("<"):  # import-time code of a test module or conftest, not a test function
            continue
        names = [(path, full_name(read(path), line, name)) for path, line, name, _ in stack]
        api = next((n for (path, _, c, _), n in zip(stack, names) if not is_test(path) and not c.startswith("<")), None)
        if api is None:
            continue
        length = sum(not is_test(path) for path, *_ in stack)
        trace = "".join(f"File {p}, line {ln}, in {n[1]}\n" + (f"    {ctx}\n" if ctx else "")
                        for (p, ln, _, ctx), n in zip(stack, names))  # fmt: skip
        if api not in found or length < found[api]["length"]:
            found[api] = dict(length=length, trace=trace, test=names[0], reaches=names[-1])
    return found


def rank_targets(entries: list[dict], unreached: list[dict], max_targets: int, per_function: int) -> list[dict]:
    """Targets in rounds, so that varied code gets a slot: the best entry point of every changed function that developer
    tests reach (groups ordered by their shortest trace), then the changed functions that no developer test reaches
    (in diff order), then the second-best entry point of every changed function, the third, and so on; at most
    per_function entry points per changed function and max_targets in all. Within a changed function, a shorter trace
    comes first and, between equally short ones, a function name not yet chosen. entries: dicts with file, function,
    length and reaches (file, function of the changed function)."""
    groups = defaultdict(list)
    for e in sorted(entries, key=lambda e: (e["length"], e["file"], e["function"])):
        groups[e["reaches"]].append(e)
    chosen = []
    for group in groups.values():
        names, ordered, rest = Counter(), [], list(group)
        while rest and len(ordered) < per_function:
            best = min(rest, key=lambda e: (e["length"], names[e["function"].split("::")[-1]], e["file"], e["function"]))
            names[best["function"].split("::")[-1]] += 1
            ordered.append(best)
            rest.remove(best)
        chosen.append(ordered)
    rounds = [[g[i] for g in chosen if len(g) > i] for i in range(per_function)]
    return (rounds[0] + unreached + [e for r in rounds[1:] for e in r])[:max_targets]


def test_source(source: str | None, function: str) -> str:
    """The code of one test function (its first EXAMPLE_LINES lines)."""
    lines = (source or "").splitlines()
    for name, start, end, _ in outline(source):
        if name == function or name.split("::")[-1] == function.split("::")[-1]:
            code = lines[start - 1 : end]
            return "\n".join(code[:EXAMPLE_LINES] + (["    ..."] if len(code) > EXAMPLE_LINES else []))
    return ""


def test_dir(stacks: list[list], test_ids: list[str]) -> str:
    """Folder for the generated test: the folder whose test files most often reach the changed code, else the folder
    with the most developer tests, else tests."""
    files = [s[0][0] for s in stacks] or [t.split("::")[0] for t in test_ids]
    folders = Counter(str(PurePosixPath(f).parent) for f in files if f.endswith(".py"))
    return folders.most_common(1)[0][0] if folders else "tests"
