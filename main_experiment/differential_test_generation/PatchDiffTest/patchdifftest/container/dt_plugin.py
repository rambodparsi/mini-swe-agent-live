"""pytest plugin, loaded with PYTEST_PLUGINS=dt_plugin (Python 3.8+, inside the container).

Writes $DT_OUT/outcomes.json and $DT_OUT/session.json (pytest's exit status; 2 = interrupted, e.g. by the time limit)
from the main process (also under xdist), also when the session is interrupted with SIGINT: {test id: outcome} with outcome passed, failed
(an assertion failed), error (another exception, or a setup error) or skipped, and $DT_OUT/details.json: {test id:
{type, message, line, code}} for tests that did not pass, where type and message describe the exception, and line and
code give the last line of the test file in the traceback. A test file that cannot be imported is one entry, its path,
with outcome error.

With $DT_TEST_TIMEOUT (seconds) set, a test that runs longer is stopped with a TimeoutError (SIGALRM, in the thread
that runs it), so that one hung test does not hold the whole suite until its time limit.

The main process also appends every outcome to $DT_OUT/outcomes.partial.jsonl as soon as it is known, so that a run
killed before the session ends (a test that hangs past the time limit and ignores SIGINT) keeps the outcomes of the
tests it finished.
"""

import json
import os
import re
import signal
import threading
from pathlib import Path

import pytest

import dt_trace  # noqa: F401  (makes dt_trace a builtin in every pytest process)

_outcomes, _details, _main = {}, {}, [True]
_TYPE = re.compile(r"^([\w.]+(?:Error|Exception|Warning|Exit|Interrupt|Failed|Iteration)\w*|[\w.]*Error):")


def _detail(report):
    longrepr, out = report.longrepr, {"type": "", "message": "", "line": None, "code": ""}
    crash = getattr(longrepr, "reprcrash", None)
    text = crash.message if crash is not None else str(longrepr or "")
    if crash is None:  # collection error: the exception is on the last "E   Type: message" line
        found = [x[1:].strip() for x in text.splitlines() if x.startswith("E ") and _TYPE.match(x[1:].strip())]
        text = found[-1] if found else text[-400:]
    match = _TYPE.match(text.strip())
    out["type"] = match.group(1).split(".")[-1] if match else ("AssertionError" if text.startswith("assert") else "")
    out["message"] = text.strip()[:400]
    test_file = report.nodeid.split("::")[0]
    for entry in getattr(getattr(longrepr, "reprtraceback", None), "reprentries", []) or []:
        loc = getattr(entry, "reprfileloc", None)
        if loc is not None and str(loc.path).endswith(test_file):
            out["line"] = loc.lineno
            lines = [x for x in getattr(entry, "lines", []) if x.startswith(">")]
            out["code"] = lines[-1][1:].strip()[:300] if lines else ""
    return out


def _expired(signum, frame):
    raise TimeoutError(f"test ran longer than DT_TEST_TIMEOUT={os.environ['DT_TEST_TIMEOUT']} s")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    limit = float(os.environ.get("DT_TEST_TIMEOUT") or 0)
    armed = limit > 0 and hasattr(signal, "SIGALRM") and threading.current_thread() is threading.main_thread()
    if armed:
        previous = signal.signal(signal.SIGALRM, _expired)
        signal.setitimer(signal.ITIMER_REAL, limit)
    try:
        yield
    finally:
        if armed:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)


def pytest_configure(config):
    _main[0] = not hasattr(config, "workerinput")


def _record(nodeid, outcome, detail=None):
    _outcomes[nodeid] = outcome
    if detail is not None:
        _details[nodeid] = detail
    if _main[0]:
        with open(Path(os.environ["DT_OUT"]) / "outcomes.partial.jsonl", "a") as f:
            f.write(json.dumps({"id": nodeid, "outcome": outcome, "detail": detail}) + "\n")


def pytest_runtest_logreport(report):
    if report.failed and report.when != "call":
        _record(report.nodeid, "error", _detail(report))
    elif report.when == "call":
        detail = _detail(report) if report.failed else None
        outcome = ("failed" if detail["type"] in ("AssertionError", "Failed", "") else "error") if detail else report.outcome
        _record(report.nodeid, outcome, detail)
    elif report.skipped and report.nodeid not in _outcomes:
        _record(report.nodeid, "skipped")


def pytest_collectreport(report):
    if report.failed:
        _record(report.nodeid, "error", _detail(report))


def pytest_sessionfinish(session, exitstatus):
    if hasattr(session.config, "workerinput"):
        return
    out = Path(os.environ["DT_OUT"])
    (out / "session.json").write_text(json.dumps({"exitstatus": int(exitstatus)}))
    for name, data in (("outcomes.json", _outcomes), ("details.json", _details)):
        path = out / name
        previous = json.loads(path.read_text()) if path.exists() else {}
        path.write_text(json.dumps({**previous, **data}, indent=0, sort_keys=True))
