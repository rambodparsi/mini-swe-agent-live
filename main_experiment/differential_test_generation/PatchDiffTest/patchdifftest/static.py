"""Static comparison of patches: Type-1 identity of the changed code (Roy, Cordy & Koschke 2009), as in part 3 of the
sampling (task_agent_sampling/3_patches/analyse_patches.py), and the functions a patch adds, modifies or deletes."""

import ast
import functools
import io
import re
import tokenize
import warnings
from pathlib import PurePosixPath

from patchdifftest.common import file_kind, split_diff

HASH_COMMENTS = {".py", ".pyi", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".txt", ".pyx"}
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
META = ("+++", "---", "diff --git", "index ", "new file", "deleted file", "similarity", "rename ", "old mode",
        "new mode", "\\")  # fmt: skip
STRING = re.compile(r"[rRbBuUfF]{0,2}(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')")


def _scan_comment(line: str) -> str:
    quote, i = None, 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#":
            return line[:i]
        i += 1
    return line


def _strip_comments(lines: list[str], path: str) -> list[str]:
    suffix = PurePosixPath(path).suffix.lower()
    if suffix not in HASH_COMMENTS:
        return lines
    out, done = list(lines), set()
    if suffix in (".py", ".pyi", ".pyx"):
        try:
            for tok in tokenize.generate_tokens(io.StringIO("\n".join(lines) + "\n").readline):
                row = tok.start[0] - 1
                if tok.type == tokenize.COMMENT and row < len(out):
                    out[row] = out[row][: tok.start[1]]
                done.add(row)
        except (tokenize.TokenError, IndentationError, SyntaxError):
            pass
    return [x if i in done else _scan_comment(x) for i, x in enumerate(out)]


def _squeeze(text: str) -> str:
    """Removes whitespace outside string literals."""
    out, i = [], 0
    for m in STRING.finditer(text):
        out += [re.sub(r"\s+", "", text[i : m.start()]), m.group(0)]
        i = m.end()
    return "".join(out + [re.sub(r"\s+", "", text[i:])])


def _hunks(patch: str) -> dict[str, list[list[tuple[str, str]]]]:
    """Code files of a patch (no test or doc files) -> hunks as lists of (sign, text)."""
    out = {}
    for path, diff in split_diff(patch).items():
        if file_kind(path) in ("doc", "test"):
            continue
        hunks, current = [], None
        for line in diff.splitlines():
            if HUNK.match(line):
                current = []
                hunks.append(current)
            elif current is not None and not line.startswith(META):
                current.append((line[:1] if line[:1] in "+-" else " ", line[1:]))
        if any(s in "+-" for h in hunks for s, _ in h):
            out[path] = hunks
    return out


def blocks(patch: str) -> dict[str, list[tuple]]:
    """Per file: blocks (before, removed, added, after) of Type-1 normalized changed lines. Comments, blank lines and
    whitespace outside string literals are removed, continuation lines are joined; the indentation of a Python line is
    kept (it is syntax). A block whose removed and added code are equal after this is no change."""
    out = {}
    for path, hunks in _hunks(patch).items():
        python, found = PurePosixPath(path).suffix.lower() in (".py", ".pyi", ".pyx"), []
        for hunk in hunks:
            texts = _strip_comments([t for _, t in hunk], path)
            depth, joined, seq = {"-": 0, "+": 0}, {"-": False, "+": False}, []
            for (sign, _), text in zip(hunk, texts):
                sides = "-+" if sign == " " else sign
                indent = len(text) - len(text.lstrip())
                opened = python and (depth[sides[0]] > 0 or joined[sides[0]])
                backslash = text.rstrip().endswith("\\")
                text = text.rstrip().removesuffix("\\")
                for side in sides:
                    code = STRING.sub("", text)
                    depth[side] = max(0, depth[side] + sum(map(code.count, "([{")) - sum(map(code.count, ")]}")))
                    joined[side] = backslash
                if text := _squeeze(text):
                    seq.append((sign, text if not python or opened else f"{indent}>{text}"))
            i = 0
            while i < len(seq):
                if seq[i][0] == " ":
                    i += 1
                    continue
                j = i
                while j < len(seq) and seq[j][0] != " ":
                    j += 1
                removed = "".join(t for s, t in seq[i:j] if s == "-")
                added = "".join(t for s, t in seq[i:j] if s == "+")
                if removed != added:
                    found.append((seq[i - 1][1] if i else None, removed, added, seq[j][1] if j < len(seq) else None))
                i = j
        if found:
            out[path] = found
    return out


def identical(a: str, b: str) -> bool:
    """Exact or Type-1: the same normalized changes at the same places (same files, same neighbouring lines; a
    neighbour that one patch does not show is no conflict). Two empty patches are identical."""
    if a.rstrip("\n") == b.rstrip("\n"):
        return True
    ba, bb = blocks(a), blocks(b)
    if not ba or set(ba) != set(bb):
        return False
    for path in ba:
        if len(ba[path]) != len(bb[path]):
            return False
        for (b1, r1, d1, a1), (b2, r2, d2, a2) in zip(ba[path], bb[path]):
            if (r1, d1) != (r2, d2) or None not in (b1, b2) and b1 != b2 or None not in (a1, a2) and a1 != a2:
                return False
    return True


def _start(node: ast.AST) -> int:
    return min([d.lineno for d in getattr(node, "decorator_list", [])] + [node.lineno])


@functools.lru_cache(maxsize=2048)
def outline(source: str | None) -> tuple[tuple, ...]:
    """Outermost functions of a file as (name, start, end, def line); methods are named `Outer.Inner::method`, as in
    PatchDiff; a nested function belongs to the function that contains it. Lines are 1-based. Cached: the trace
    summary asks for the same files once per frame."""
    try:
        with warnings.catch_warnings():  # project code may hold invalid escapes such as "\s" in plain strings
            warnings.simplefilter("ignore")
            tree = ast.parse(source or "")
    except (SyntaxError, ValueError):
        return ()
    found = []

    def visit(node: ast.AST, chain: list[str]):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = ".".join(chain) + "::" + child.name if chain else child.name
                found.append((name, _start(child), child.end_lineno, child.lineno))
            elif isinstance(child, ast.ClassDef):
                visit(child, [*chain, child.name])
            else:
                visit(child, chain)

    visit(tree, [])
    return tuple(sorted(found, key=lambda f: f[1]))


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


def changed_functions(patch: str, before: dict[str, str | None], after: dict[str, str | None]) -> list[dict]:
    """Functions of the source files of a patch that it adds, modifies or deletes, in the order of the diff."""
    out = []
    for path, diff in split_diff(patch).items():
        if file_kind(path) != "source":
            continue
        old, new = outline(before.get(path)), outline(after.get(path))
        old_names, new_names, lines = {f[0] for f in old}, {f[0] for f in new}, changed_lines(diff)
        for name, start, end, _ in new:
            if any(start <= n <= end for n in lines):
                out.append(dict(file=path, function=name, change="modified" if name in old_names else "added"))
        out += [dict(file=path, function=f[0], change="deleted") for f in old if f[0] not in new_names]
    return out
