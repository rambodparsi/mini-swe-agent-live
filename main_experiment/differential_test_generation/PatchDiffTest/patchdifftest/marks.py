"""Marks of a differing test (Design.md, Section 4), from the exception and the test line of the run in which the test
did not pass. Heuristics; their precision is assessed manually."""

import re

EXC = r"(?:excinfo|exc_info|exc|err|error|e)"
MESSAGE = re.compile(rf"\b{EXC}\.value\b|str\(\s*{EXC}(?:\.value)?\s*\)|\b{EXC}\.args\b|\.msg\b|\bmatch\s*=")
WARNING = re.compile(r"\bcaplog\b|\brecwarn\b|\bwarns?\(|\bwarnings\b|\brecords?\b|\blog_output\b")
REPR = re.compile(r"\brepr\(|__repr__|__str__")
SIGNATURE = re.compile(r"unexpected keyword argument|positional argument|required positional|takes \d+|missing \d+ required")


def marks(outcome_1: str, detail_1: dict, outcome_2: str, detail_2: dict) -> list[str]:
    failing = [d for o, d in ((outcome_1, detail_1), (outcome_2, detail_2)) if o in ("failed", "error")]
    found = []
    for d in failing:
        kind, message, code = d.get("type", ""), d.get("message", ""), d.get("code", "")
        if kind in ("ImportError", "ModuleNotFoundError", "AttributeError", "NameError") or (
            kind == "TypeError" and SIGNATURE.search(message)
        ):
            found.append("missing-API")
        if "Regex pattern did not match" in message or kind == "AssertionError" and MESSAGE.search(code):
            found.append("message-only")
        if "DID NOT WARN" in message or kind == "AssertionError" and WARNING.search(code):
            found.append("warning/log-only")
        if kind == "AssertionError" and REPR.search(code):
            found.append("repr-only")
    return sorted(set(found))
