"""`difftest [FILE] [--runs N] [--versions base,1,2] [--trace] [--json PATH]` (Python 3.8+, inside the container).

Runs a test file under the base commit, Patch 1 and Patch 2 and shows each test's outcome under the three versions,
the exception of each test that did not pass, and warnings for the validity rules V1-V3. FILE defaults to
/work/test_diff.py; it is copied into the repository as <test_dir>/test_difftest.py so that it sees the repository's
conftest files.

The repository is not trusted: before the first run and after the last, its tracked files are restored from
<store>/pristine.tar. For a version, the files that either patch changes are copied from <store>/files/<version>/
(a file missing there does not exist in that version) and, with --trace, the instrumented files from
<store>/traced/<version>/. Settings come from <store>/config.json (repo, store, test_dir, runner, timeout, files,
project).
"""

import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import dt_validity  # noqa: E402

STORE = Path(os.environ.get("DT_STORE", "/difftest"))
CONFIG = json.loads((STORE / "config.json").read_text())
REPO = Path(CONFIG["repo"])
NAMES = {"base": "base", "1": "Patch 1", "2": "Patch 2"}
TAIL = 30


def restore():
    with tarfile.open(STORE / "pristine.tar") as tar:
        tar.extractall(REPO)


def switch(version, trace):
    for f in CONFIG["files"]:
        src, dst = STORE / "files" / version / f, REPO / f
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(src), str(dst))
        elif dst.exists():
            dst.unlink()
    traced = STORE / "traced" / version
    if trace and traced.is_dir():
        for src in (p for p in traced.rglob("*") if p.is_file()):
            dst = REPO / src.relative_to(traced)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(src), str(dst))


def run(version, test, trace):
    """One pytest process; returns ({test: outcome}, {test: details}, [stacks], output)."""
    out = STORE / "out" / "run"
    shutil.rmtree(str(out), ignore_errors=True)
    out.mkdir(parents=True)
    env = dict(os.environ, DT_OUT=str(out), PYTEST_PLUGINS="dt_plugin", UV_NO_SYNC="1")
    env["PYTHONPATH"] = str(STORE) + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    switch(version, trace)
    try:
        cmd = "{} -p no:cacheprovider -p no:randomly -rA {}".format(CONFIG["runner"], test)
        p = subprocess.run(cmd, shell=True, cwd=str(REPO), env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=CONFIG["timeout"])  # fmt: skip
        output = p.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as e:
        output = (e.stdout or b"").decode(errors="replace") + "\nTIMEOUT after {} s".format(CONFIG["timeout"])
    finally:
        switch("base", False)
    read = lambda name: json.loads((out / name).read_text()) if (out / name).exists() else {}  # noqa: E731
    stacks = [json.loads(x) for f in out.glob("traces.*.jsonl") for x in f.read_text().splitlines()]
    outcomes, details = read("outcomes.json"), read("details.json")
    module_error = outcomes.get(test)
    if module_error == "error":  # the file failed to import: its tests count as errors with the import's exception
        details.setdefault("*", details.get(test, {}))
    return outcomes, details, stacks, output


def expand(results):
    """Tests collected under any version; under a version whose import failed, they get its error."""
    ids = sorted({t for runs in results.values() for o, *_ in runs for t in o if "::" in t})
    for runs in results.values():
        for outcomes, details, _, _ in runs:
            if "*" in details:
                for t in ids:
                    outcomes.setdefault(t, "error")
                    details.setdefault(t, details["*"])
    return ids


def main():
    args, opts = [], {"--runs": "1", "--versions": "base,1,2", "--json": ""}
    argv, trace = iter(sys.argv[1:]), False
    for a in argv:
        if a in opts:
            opts[a] = next(argv)
        elif a == "--trace":
            trace = True
        else:
            args.append(a)
    source = Path(args[0] if args else "/work/test_diff.py")
    if not source.is_file():
        sys.exit("difftest: {} not found".format(source))
    versions, runs = opts["--versions"].split(","), int(opts["--runs"])
    test = "{}/test_difftest.py".format(CONFIG["test_dir"])
    restore()
    shutil.copy(str(source), str(REPO / test))
    results = {}
    try:
        for v in versions:
            results[v] = [run(v, test, trace) for _ in range(runs)]
    finally:
        (REPO / test).unlink()
        restore()
    ids = expand(results)
    warnings = dt_validity.check(source.read_text(errors="replace"), CONFIG.get("project", []))
    if opts["--json"]:
        data = {v: [dict(outcomes=o, details=d, stacks=s) for o, d, s, _ in r] for v, r in results.items()}
        Path(opts["--json"]).write_text(json.dumps(dict(tests=ids, versions=data, warnings=warnings)))
    report(source, test, ids, versions, results, warnings)


def report(source, test, ids, versions, results, warnings):
    first = {v: results[v][0] for v in versions}
    width = max([len(t.split("::", 1)[-1]) for t in ids] + [4])
    print("difftest: {} ran as {} under {}\n".format(source, test, ", ".join(NAMES[v] for v in versions)))
    print("{:<{w}}  ".format("test", w=width) + "  ".join("{:<8}".format(NAMES[v]) for v in versions))
    differing = [t for t in ids if "1" in first and "2" in first and first["1"][0].get(t) != first["2"][0].get(t)]
    for t in ids:
        cells = "  ".join("{:<8}".format(first[v][0].get(t, "-")) for v in versions)
        print("{:<{w}}  {}{}".format(t.split("::", 1)[-1], cells, "  <- differs" if t in differing else "", w=width))
    if not ids:
        print("(no test was collected under any version)")
    elif "1" in first and "2" in first:
        print("\n{} of {} tests have a different outcome under Patch 1 and Patch 2.".format(len(differing), len(ids)))
    shown = [(t, v) for t in ids for v in versions if first[v][0].get(t) in ("failed", "error")]
    if shown:
        print("\nTests that did not pass:")
        for t, v in shown:
            d = first[v][1].get(t, {})
            print("  {} under {}: {}".format(t.split("::", 1)[-1], NAMES[v], (d.get("message") or "").splitlines()[0][:200] if d.get("message") else ""))
    if warnings:
        print("\nValidity warnings (rules V1-V3; such tests are flagged when the run is evaluated):")
        for w in warnings:
            print("  line {} {}: {}".format(w["line"], w["rule"], w["code"]))
    for v in versions:  # the raw output only where the summary cannot explain: nothing collected, or an import failed
        outcomes, details, _, output = first[v]
        if not outcomes or "*" in details:
            print("\n===== {} output (last {} lines) =====".format(NAMES[v], TAIL))
            print("\n".join(output.splitlines()[-TAIL:]))


if __name__ == "__main__":
    main()
