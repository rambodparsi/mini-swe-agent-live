"""Static check of a generated test file against the validity rules V1-V3 (Design.md, Section 4). Python 3.8+: used by
`difftest` inside the container and by stage 5 on the host.

V1 private state: reads, calls or asserts on a private attribute, method or function (one leading underscore, or a
   mangled name; special methods and the public namedtuple methods are not private), except through self or cls.
V2 replaced project code: patches, mocks or assigns a function, class, module or attribute of the project itself
   (`project` = the project's top-level module names); replacing anything else is permitted.
V3 code inspection: reads the project's source files or inspects its code objects (inspect.getsource and relatives,
   dis, __code__, ast.parse of source text, open or read_text of a .py file or of __file__); signatures are permitted.
"""

import ast

PUBLIC = {"_asdict", "_replace", "_fields", "_make", "_field_defaults"}
PATCHERS = {"patch", "patch.object", "patch.dict", "patch.multiple", "mock.patch", "mock.patch.object",
            "mock.patch.dict", "mock.patch.multiple", "unittest.mock.patch", "unittest.mock.patch.object",
            "mocker.patch", "mocker.patch.object", "mocker.patch.dict", "mocker.patch.multiple",
            "monkeypatch.setattr", "monkeypatch.delattr", "monkeypatch.setitem", "setattr", "delattr"}  # fmt: skip
INSPECT = {"inspect.getsource", "inspect.getsourcelines", "inspect.getsourcefile", "inspect.getfile",
           "inspect.findsource", "inspect.getcomments", "getsource", "getsourcelines", "ast.parse"}  # fmt: skip
CODE_ATTRS = {"__code__", "co_code", "co_consts", "co_names", "func_code"}


def private(name):
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__")) and name not in PUBLIC


def dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def root(node):
    while isinstance(node, (ast.Attribute, ast.Call, ast.Subscript)):
        node = node.func if isinstance(node, ast.Call) else node.value
    return node.id if isinstance(node, ast.Name) else ""


def check(source, project):
    """[{rule, line, code}] for one test file; a file that does not parse gives no findings."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    lines, project, bound, found = source.splitlines(), set(project), set(), []

    def add(rule, node):
        code = lines[node.lineno - 1].strip() if 0 < node.lineno <= len(lines) else ""
        if (rule, node.lineno) not in {(f["rule"], f["line"]) for f in found}:
            found.append({"rule": rule, "line": node.lineno, "code": code[:200]})

    def in_project(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value.split(".")[0] in project
        return root(node) in bound

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bound |= {a.asname or a.name.split(".")[0] for a in node.names if a.name.split(".")[0] in project}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or "").split(".")[0] in project:
            bound |= {a.asname or a.name for a in node.names}
            if any(private(a.name) for a in node.names):
                add("V1", node)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            if private(node.attr) and root(node.value) not in ("self", "cls"):
                add("V1", node)
            if node.attr in CODE_ATTRS:
                add("V3", node)
        elif isinstance(node, ast.Call):
            name, args = dotted(node.func), node.args
            if name in ("getattr", "hasattr") and len(args) > 1 and isinstance(args[1], ast.Constant):
                if isinstance(args[1].value, str) and private(args[1].value):
                    add("V1", node)
            if name in PATCHERS and args and in_project(args[0]):
                add("V2", node)
            if name in INSPECT or name.startswith("dis.") or name == "dis":
                add("V3", node)
            if name in ("open", "Path", "pathlib.Path", "io.open") or name.endswith(("read_text", "read_bytes")):
                text = ast.dump(node)
                if "__file__" in text or ".py'" in text:
                    add("V3", node)
        elif isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                if isinstance(t, ast.Attribute) and root(t) in bound:
                    add("V2", node)
    return sorted(found, key=lambda f: (f["line"], f["rule"]))
