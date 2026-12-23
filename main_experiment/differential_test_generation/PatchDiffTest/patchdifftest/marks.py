"""Marks of a differing test (Design.md, Section 4), from the exception and the test line of the run in which the test
did not pass. Heuristics; their precision is assessed manually."""

import re

EXC = r"(?:excinfo|exc_info|exc|err|error|e)"
MESSAGE = re.compile(rf"\b{EXC}\.value\b|str\(\s*{EXC}(?:\.value)?\s*\)|\b{EXC}\.args\b|\.msg\b|\bmatch\s*=")
WARNING = re.compile(r"\bcaplog\b|\brecwarn\b|\bwarns?\(|\bwarnings\b|\brecords?\b|\blog_output\b")
REPR = re.compile(r"\brepr\(|__repr__|__str__")
SIGNATURE = re.compile(r"unexpected keyword argument|positional argument|required positional|takes \d+|missing \d+ required")


def missing_api(kind: str, message: str, project: list[str]) -> bool:
    """One patch lacks a name, argument or command-line option of the project: an import or attribute error that names
    a project module, a call with arguments the function does not take, or argparse's usage error (SystemExit 2) for
    the same command line that the other patch accepts."""
    names = re.findall(r"'([\w.]+)'", message)
    in_project = any(n.split(".")[0] in project for n in names)
    return (kind in ("ImportError", "ModuleNotFoundError", "AttributeError") and in_project
            or kind == "TypeError" and bool(SIGNATURE.search(message))
            or kind == "SystemExit" and message.strip().endswith(": 2"))  # fmt: skip


def marks(outcome_1: str, detail_1: dict, outcome_2: str, detail_2: dict, project: list[str]) -> list[str]:
    failing = [d for o, d in ((outcome_1, detail_1), (outcome_2, detail_2)) if o in ("failed", "error")]
    found = []
    for d in failing:
        kind, message, code = d.get("type", ""), d.get("message", ""), d.get("code", "")
        if missing_api(kind, message, project):
            found.append("missing-API")
        if "Regex pattern did not match" in message or kind == "AssertionError" and MESSAGE.search(code):
            found.append("message-only")
        if "DID NOT WARN" in message or kind == "AssertionError" and WARNING.search(code):
            found.append("warning/log-only")
        if kind == "AssertionError" and REPR.search(code):
            found.append("repr-only")
    return sorted(set(found))
