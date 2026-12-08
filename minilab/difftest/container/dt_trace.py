"""Call-trace logger, inserted as a decorator above each patch-modified function (PatchDiff's log_call_trace).

Runs inside the task container (Python 3.8+). Each distinct call stack is written once per process to
$DT_OUT/traces.<pid>.jsonl as [[file, line, function, source line], ...], innermost frame last; the last entry is the
modified function itself, at its first line in the original file. Line numbers of instrumented files are mapped back
on the host. Importing it makes `dt_trace` a builtin, so the one-line decorator `@dt_trace.trace(...)` needs no import
in the instrumented file (valid in Python 3.8); a difftest.pth file in each site-packages imports it at start-up, also in
subprocesses.
"""

import builtins
import functools
import inspect
import json
import linecache
import os
import sys
from pathlib import Path

LIMIT = 100_000
_seen = set()


def _log(func, line, name):
    if len(_seen) >= LIMIT:
        return
    frame, key = sys._getframe(2), []
    while frame is not None:
        key.append((frame.f_code.co_filename, frame.f_lineno, frame.f_code.co_name))
        frame = frame.f_back
    key = tuple(reversed(key))
    if key in _seen:
        return
    _seen.add(key)
    stack = [[f, n, c, linecache.getline(f, n).strip() or None] for f, n, c in key]
    stack.append([func.__code__.co_filename, line, name, None])
    with (Path(os.environ["DT_OUT"]) / f"traces.{os.getpid()}.jsonl").open("a") as out:
        out.write(json.dumps(stack) + "\n")


def trace(line, name):
    def decorator(func):
        if inspect.iscoroutinefunction(func):

            @functools.wraps(func)
            async def wrapper_calltrace_difftest(*args, **kwargs):
                _log(func, line, name)
                return await func(*args, **kwargs)

        else:

            @functools.wraps(func)
            def wrapper_calltrace_difftest(*args, **kwargs):
                _log(func, line, name)
                return func(*args, **kwargs)

        return wrapper_calltrace_difftest

    return decorator


builtins.dt_trace = sys.modules[__name__]
