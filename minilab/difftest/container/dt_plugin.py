"""pytest plugin for the developer suite, loaded with PYTEST_PLUGINS=dt_plugin (Python 3.8+, inside the container).

Writes $DT_OUT/outcomes.json ({test id: passed / failed / skipped / error}, from the main process, also under xdist; a
file that fails to import is one entry, its path, with error) and
$DT_OUT/modules.<pid>.txt (the files of all modules imported by each process: PatchDiff's triggered files).
"""

import json
import os
import sys
from pathlib import Path

import dt_trace  # noqa: F401  (makes dt_trace a builtin in every pytest process)

_outcomes = {}


def pytest_runtest_logreport(report):
    if report.failed and report.when != "call":
        _outcomes[report.nodeid] = "error"
    elif report.when == "call" or (report.skipped and report.nodeid not in _outcomes):
        _outcomes[report.nodeid] = report.outcome


def pytest_collectreport(report):
    if report.failed:
        _outcomes[report.nodeid] = "error"


def pytest_sessionfinish(session):
    out = Path(os.environ["DT_OUT"])
    with (out / f"modules.{os.getpid()}.txt").open("a") as f:
        f.writelines(m.__file__ + "\n" for m in list(sys.modules.values()) if getattr(m, "__file__", None))
    if hasattr(session.config, "workerinput"):
        return
    path = out / "outcomes.json"
    previous = json.loads(path.read_text()) if path.exists() else {}
    path.write_text(json.dumps({**previous, **_outcomes}, indent=0, sort_keys=True))
