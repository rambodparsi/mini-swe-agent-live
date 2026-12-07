"""Static comparison of patches (Stage 1): file kinds, canonical form, entities and clone types.

Canonical form = ast.parse, docstrings removed, ast.unparse (drops comments, docstrings, formatting; Peng et al.).
Entity = function or method by qualified name (`Class.method`, `outer.<locals>.inner`), plus the pseudo-entities
`<module>` (top-level statements) and `Class.<body>` (class-body statements); imports are tracked separately.
Clone types of a pair of code states: T1 (equal canonical forms), T2-rename (equal after consistent renaming of local
variables), T2-literal (equal after also abstracting literals and the remaining identifiers), else "T3/NC".
"""

import ast
import copy
import re
from pathlib import PurePosixPath

from minilab.scripts.task_tables import is_test_path

DOC_SUFFIXES = {".md", ".rst", ".txt", ".adoc"}
DOC_NAMES = re.compile(
    r"^(changes|changelog|history|news|release|authors|contributors)|\.lock$|^package-lock\.json$", re.I
)
DOC_DIRS = {"doc", "docs", "changes", "changelog", "changelog.d", "news", "releasenotes"}
FILE = re.compile(r"^diff --git a/(\S+) b/(\S+)", re.M)
CLONE_ORDER = ["T1", "T2-rename", "T2-literal", "T3/NC"]


def file_kind(path: str) -> str:
    """test, source (.py), doc (docs, changelogs, release notes, lock files: recorded, not compared) or other
    (non-Python files the program reads at run time, compared as text)."""
    p = PurePosixPath(path)
    if is_test_path(path) or p.name == "conftest.py":
        return "test"
    if p.suffix == ".py":
        return "source"
    parts = {x.lower() for x in p.parts[:-1]}
    if p.suffix.lower() in DOC_SUFFIXES or parts & DOC_DIRS or DOC_NAMES.match(p.name):
        return "doc"
    return "other"


def split_diff(patch: str) -> dict[str, str]:
    """{path: diff of that file} for a unified git diff (path = the b/ side)."""
    starts = [m.start() for m in FILE.finditer(patch or "")] + [len(patch or "")]
    return {FILE.match(patch[s:e]).group(2): patch[s:e] for s, e in zip(starts, starts[1:])}


def _strip_docstrings(tree: ast.AST) -> ast.AST:
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                node.body = node.body[1:] or [ast.Pass()]
    return tree


def parse(source: str | None) -> ast.Module | None:
    """AST without docstrings; None for a missing file, a syntax error gives None too (caller flags it)."""
    if source is None:
        return None
    try:
        return _strip_docstrings(ast.parse(source))
    except SyntaxError:
        return None


def canonical(source: str | None) -> str | None:
    tree = parse(source)
    if tree is None:
        return None if source is None else "\n".join(line.rstrip() for line in source.strip().splitlines())
    return ast.unparse(tree)


def _without_nested(node: ast.AST) -> ast.AST:
    """Copy of a def/class whose nested defs and classes are replaced by a reference, so they count separately."""
    node = copy.deepcopy(node)
    for parent in ast.walk(node):
        for field in ("body", "orelse", "finalbody", "handlers"):
            stmts = getattr(parent, field, None)
            if isinstance(stmts, list):
                setattr(parent, field, [ast.Expr(ast.Name(f"__def_{s.name}")) if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and s is not node else s for s in stmts])  # fmt: skip
    return node


def entities(source: str | None) -> tuple[dict[str, str], set[str]]:
    """({entity: canonical code}, {import statements}) of one file. A function's own statements belong to the
    function; nested defs and classes are separate entities; a class's head (bases, decorators) and its non-method
    statements form `Class.<body>`; top-level statements form `<module>`."""
    tree = parse(source)
    if tree is None:
        return {}, set()
    found, imports = {}, set()

    def visit(stmts, prefix: str, owner: str | None, head: str = ""):
        loose = []
        for s in stmts:
            if isinstance(s, (ast.Import, ast.ImportFrom)):
                imports.add(ast.unparse(s))
            elif isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found[f"{prefix}{s.name}"] = ast.unparse(_without_nested(s))
                visit(s.body, f"{prefix}{s.name}.<locals>.", None)
            elif isinstance(s, ast.ClassDef):
                stub = ast.ClassDef(s.name, s.bases, s.keywords, [ast.Pass()], s.decorator_list, [])
                visit(s.body, f"{prefix}{s.name}.", f"{prefix}{s.name}.<body>", ast.unparse(stub))
            elif owner:
                loose.append(ast.unparse(s))
        if owner and (loose or head):
            found[owner] = "\n".join([head, *loose]).strip()

    visit(tree.body, "", "<module>")
    return found, imports


class _Renamer(ast.NodeTransformer):
    """Renames local variables of every function consistently (v0, v1, …); parameters, attributes, globals stay."""

    def __init__(self):
        self.scopes: list[dict[str, str]] = []

    def _locals(self, fn) -> set[str]:
        params = {a.arg for a in fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs}
        params |= {a.arg for a in (fn.args.vararg, fn.args.kwarg) if a}
        declared = {n for s in ast.walk(fn) if isinstance(s, (ast.Global, ast.Nonlocal)) for n in s.names}
        names = []
        for node in ast.walk(fn):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id not in names:
                names.append(node.id)
            elif isinstance(node, ast.ExceptHandler) and node.name and node.name not in names:
                names.append(node.name)
        return [n for n in names if n not in params | declared]

    def _function(self, fn):
        self.scopes.append({name: f"v{i}" for i, name in enumerate(self._locals(fn))})
        self.generic_visit(fn)
        self.scopes.pop()
        return fn

    visit_FunctionDef = visit_AsyncFunctionDef = _function

    def _lookup(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    def visit_Name(self, node):
        node.id = self._lookup(node.id)
        return node

    def visit_ExceptHandler(self, node):
        if node.name:
            node.name = self._lookup(node.name)
        self.generic_visit(node)
        return node


class _Abstracter(ast.NodeTransformer):
    """Replaces every literal by its type and every remaining identifier by a placeholder (T2-literal check)."""

    def visit_Constant(self, node):
        return ast.Constant(type(node.value).__name__)

    def visit_Name(self, node):
        return ast.Name("ID", node.ctx)

    def visit_Attribute(self, node):
        self.generic_visit(node)
        node.attr = "ATTR"
        return node

    def visit_arg(self, node):
        node.arg = "ARG"
        return node


def _forms(source: str | None) -> tuple[str | None, str | None, str | None]:
    """(canonical, renamed, abstracted) forms of one piece of code."""
    tree = parse(source)
    if tree is None:
        c = canonical(source)
        return c, c, c
    renamed = _Renamer().visit(copy.deepcopy(tree))
    abstracted = _Abstracter().visit(copy.deepcopy(renamed))
    return ast.unparse(tree), ast.unparse(renamed), ast.unparse(abstracted)


def clone_type(pairs: list[tuple[str | None, str | None]]) -> str:
    """Weakest clone type over several (code a, code b) pairs, e.g. all changed files of two patches."""
    forms = [(_forms(a), _forms(b)) for a, b in pairs]
    for level, label in enumerate(["T1", "T2-rename", "T2-literal"]):
        if all(fa[level] == fb[level] for fa, fb in forms):
            return label
    return "T3/NC"


def changed_entities(before: dict[str, str], after: dict[str, str]) -> dict[str, str]:
    """{entity: added|deleted|modified} between two entity maps of the same file."""
    out = {}
    for name in before.keys() | after.keys():
        if name not in after:
            out[name] = "deleted"
        elif name not in before:
            out[name] = "added"
        elif before[name] != after[name]:
            out[name] = "modified"
    return out


def where(ea: set[str], eb: set[str]) -> tuple[str, float]:
    """Axis W (Same / Overlapping / Disjoint) and the Jaccard index of two changed-entity sets."""
    union = ea | eb
    jac = len(ea & eb) / len(union) if union else 1.0
    return ("Same" if ea == eb else "Disjoint" if not ea & eb else "Overlapping"), round(jac, 3)
