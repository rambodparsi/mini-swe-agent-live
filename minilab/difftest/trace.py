"""Developer-suite call traces → target functions and prompt context: a port of PatchDiff's extractor
(Wang, Pradel & Liu, ICSE 2026; github.com/ZJU-CTAG/PatchDiff @0a8ed60, src/extractor.py, src/framework.py).

Same rules as PatchDiff, with Python's ast in place of tree-sitter. Function names follow PatchDiff:
`Outer.Inner::method` for methods, `func` for module-level functions; only outermost functions count (a nested function
belongs to the function that contains it). Differences, none of which changes which traces are found:
- test files are found with minilab's test-path rule (test/, tests/, testing/, test_*.py, *_test.py, conftest.py),
  because PatchDiff's rule (tests/ or testing/ only) misses repositories that use test/;
- the trace decorator goes directly above `def` (innermost), and each distinct stack is logged once per process;
- the suite runs once per version with a pytest plugin, instead of once per test file.
"""

import ast
import bisect
import functools
import json
import re
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

from minilab.difftest.static import file_kind, split_diff

HELPERS_DIR = Path(__file__).parent / "container"  # dt_trace.py and dt_plugin.py, copied into the container
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
TRACE_FILE = re.compile(r'File "([^"]+)", line (\d+), in (\w+)')


def is_test(path: str) -> bool:
    return path.endswith(".py") and PurePosixPath(path).name != "__init__.py" and file_kind(path) == "test"


def _tree(source: str | None) -> ast.Module | None:
    try:
        return ast.parse(source or "")
    except (SyntaxError, ValueError):
        return None


def _start(node: ast.AST) -> int:
    return min([d.lineno for d in getattr(node, "decorator_list", [])] + [node.lineno])


@functools.lru_cache(maxsize=4096)
def outline(source: str | None) -> tuple[list[tuple], list[tuple]]:
    """(functions, classes) of a file. functions: outermost functions as (full name, start, end, def line, names of
    the functions inside it, itself included); classes: classes outside any function or class as (name, start, end).
    Lines are 1-based, start includes decorators."""
    funcs, classes, tree = [], [], _tree(source)

    def visit(node: ast.AST, chain: list[str], top: bool):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                inner = {n.name for n in ast.walk(child) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
                name = ".".join(chain) + "::" + child.name if chain else child.name
                funcs.append((name, _start(child), child.end_lineno, child.lineno, frozenset(inner)))
            elif isinstance(child, ast.ClassDef):
                if top:
                    classes.append((child.name, _start(child), child.end_lineno))
                visit(child, [*chain, child.name], False)
            else:
                visit(child, chain, top)

    if tree is not None:
        visit(tree, [], True)
    return sorted(funcs, key=lambda f: f[1]), classes


def changed_lines(file_diff: str) -> set[int]:
    """Lines of the patched file touched by a one-file diff (PatchDiff: non-blank added lines at their line, non-blank
    removed lines at the line that follows them)."""
    lines, target = set(), None
    for line in file_diff.splitlines():
        if m := HUNK.match(line):
            target = int(m.group(1))
        elif target is None or line.startswith("\\"):
            continue
        elif line.startswith("+"):
            if line[1:].strip():
                lines.add(target)
            target += 1
        elif line.startswith("-"):
            if line[1:].strip():
                lines.add(target)
        else:
            target += 1
    return lines


def modified_functions(diff: str, read) -> dict[str, list[tuple]]:
    """{path: outermost functions of the patched file that the diff touches}, for the .py files of a diff;
    `read(path)` gives the patched file."""
    out = {}
    for path, d in split_diff(diff).items():
        if path.endswith(".py") and (source := read(path)):
            lines = changed_lines(d)
            out[path] = [f for f in outline(source)[0] if any(f[1] <= n <= f[2] for n in lines)]
    return out


def instrument(source: str, funcs: list[tuple]) -> tuple[str, list[int]]:
    """Puts the trace decorator directly above the `def` line of each function; returns the new source and the line
    numbers (in the new source) of the inserted lines."""
    defs = {f[3]: f for f in funcs}
    out, inserted = [], []
    for n, line in enumerate(source.splitlines(keepends=True), 1):
        if n in defs:
            inserted.append(len(out) + 1)
            indent = line[: len(line) - len(line.lstrip())]
            out.append(f"{indent}@dt_trace.trace({defs[n][1]}, {defs[n][0].split('::')[-1]!r})\n")
        out.append(line)
    return "".join(out), inserted


def clean_traces(stacks: list[list], repo: str, inserted: dict[str, list[int]]) -> list[list]:
    """Raw logged stacks → PatchDiff's trimmed stacks: line numbers of instrumented files mapped back; frames from the
    first frame of the last test file on, inside the repository, with repository-relative paths; duplicates dropped."""
    out, seen = [], set()
    for *frames, last in stacks:
        frames = [[f, n - bisect.bisect_left(inserted.get(f, []), n), c, ctx] for f, n, c, ctx in frames] + [last]
        rel = [[f[len(repo) + 1 :], *rest] if f.startswith(repo + "/") else None for f, *rest in frames]
        tests = [i for i, r in enumerate(rel) if r and is_test(r[0])]
        if not tests:
            continue
        first = next(i for i, r in enumerate(rel) if r and r[0] == rel[tests[-1]][0])
        stack = [r for r in rel[first:] if r]
        if len(stack) >= 2 and (key := json.dumps(stack)) not in seen:
            seen.add(key)
            out.append(stack)
    return out


def full_name(source: str | None, line: int, name: str) -> str:
    """PatchDiff's closest_func_by_name: the outermost function with this short name containing the line, else the
    nearest one; the name itself when there is none."""
    funcs = [f for f in outline(source)[0] if f[0].split("::")[-1] == name]
    if len(funcs) > 1:
        funcs = [f for f in funcs if f[1] <= line <= f[2]] or sorted(
            funcs, key=lambda f: line - f[2] if line > f[2] else f[1] - line
        )
    return funcs[0][0] if funcs else name


def public_apis(stacks: list[list], read) -> tuple[dict, dict, dict]:
    """PatchDiff's retrieve_public_apis: the first non-test function after the test is the public API.
    Returns {api: {(test file, test function): {(line, source line) of the call}}}, {api: relevant functions of its
    shortest trace}, {api: that trace as text}; api = (file, full name)."""
    api2test, api2relevant, api2trace = defaultdict(lambda: defaultdict(set)), defaultdict(set), {}
    for stack in stacks:
        found, trace, relevant, last_test, first_non_test = {}, "", set(), None, True
        for i, (path, line, name, context) in enumerate(stack):
            full = full_name(read(path), line, name)
            trace += f"File {path}, line {line}, in {full}\n" + (f"{context}\n" if context is not None else "")
            if is_test(path):
                last_test = (path, line, name, context)
            if i == 0:
                found["test_func"] = (path, full, line, context)
            elif first_non_test and not is_test(path):
                first_non_test = False
                found["public_api"] = (path, full)
            else:
                relevant.add((path, full))
        if "public_api" not in found or last_test is None or not found["public_api"][1] or not found["test_func"][1]:
            continue
        api = found["public_api"]
        api2test[api][found["test_func"][:2]].add((last_test[1], last_test[3]))
        relevant -= {found["test_func"], api}
        old = len(api2relevant[api])
        if old == 0 or old > len(relevant):
            api2relevant[api], api2trace[api] = relevant, trace
    return api2test, api2relevant, api2trace


def short_public_apis(trace_a: dict, trace_b: dict, limit: int) -> list[tuple]:
    """APIs ranked by their shortest trace (in lines) over both versions, ties by name; the first `limit`."""
    apis = set(trace_a) | set(trace_b)
    length = {a: min(len(t[a].splitlines()) for t in (trace_a, trace_b) if a in t) for a in apis}
    return sorted(apis, key=lambda a: (length[a], a))[:limit]


def slim_files(read, modified: dict[str, set[str]], interesting: set[tuple], api: tuple, callsites=None) -> dict:
    """PatchDiff's slim_files: each file with an interesting or modified function, keeping module-level code, the
    interesting functions and their classes; with `callsites`, test lines calling the API get `# calling <api>`."""
    interesting = interesting | {(f, n) for f, names in modified.items() for n in names}
    by_file = defaultdict(set)
    for f, n in interesting:
        by_file[f].add(n)
    out = {}
    for path, names in sorted(by_file.items()):
        content = read(path) or ""
        classes = {c for n in names if ":" in n for c in n[: n.find(":")].split(".")}
        funcs, outer = outline(content)
        drop = {i for c, s, e in outer if c not in classes for i in range(s - 1, e)}
        drop |= {i for f in funcs if f[0] not in names and not (f[4] & names) for i in range(f[1] - 1, f[2])}
        if callsites is not None:
            lines = content.splitlines()
            for (file, _), calls in callsites.items():
                for n, context in calls if file == path else ():
                    if context is not None and 0 <= n - 1 < len(lines) and lines[n - 1].strip() == context.strip():
                        lines[n - 1] += f" # calling {api[1]}"
            content = "\n".join(lines)
        kept = [x for i, x in enumerate(content.splitlines(keepends=True)) if i not in drop]
        out[path] = "".join(x for x in kept if x.strip())
    return out


def limit_test_files(files: dict[str, str], trace_a: str | None, trace_b: str | None, limit: int = 3) -> dict:
    """PatchDiff's limit_test_files, as written: the test file of each trace's first call (its pattern expects quoted
    paths, which the traces do not have, so in practice none), then the shortest files, up to `limit`."""
    selected, short = set(), sorted(files, key=lambda f: len(files[f]))[:limit]
    for trace in (trace_a, trace_b):
        if trace and trace.strip() and (m := TRACE_FILE.match(trace.strip().splitlines()[0])):
            selected.add(m.group(1))
    while short and len(selected) < limit:
        selected.add(short.pop(0))
    return {f: c for f, c in files.items() if f in selected}


def functions_in_base(read, modified: dict[str, set[str]]) -> dict[str, str]:
    """PatchDiff's target_functions_in_base: {file::function: its code at base}, for modified functions that exist
    at base."""
    out = {}
    for path, names in sorted(modified.items()):
        source = read(path) or ""
        lines = source.splitlines(keepends=True)
        for f in outline(source)[0]:
            if f[0] in names:
                out[f"{path}::{f[0]}"] = "".join(lines[f[1] - 1 : f[2]])
    return out


def slice_patch(patch: str, triggered: set[str]) -> str:
    """The files of a patch that the tests import; the whole patch when there are none."""
    kept = [d for f, d in split_diff(patch).items() if f in triggered]
    return "".join(kept) or patch


def display(files: dict[str, str]) -> str:
    return "\n".join(f"[{name}]\n{contents}\n" for name, contents in files.items())


def generated_test_dir(stacks: list[list], test_ids: list[str]) -> str:
    """Folder for a generated test: the folder whose test files most often reach the modified code in the traces,
    else the folder with the most developer tests, else tests."""
    files = [s[0][0] for s in stacks] or [t.split("::")[0] for t in test_ids]
    folders = Counter(str(PurePosixPath(f).parent) for f in files if f.endswith(".py"))
    return folders.most_common(1)[0][0] if folders else "tests"
