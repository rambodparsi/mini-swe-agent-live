"""`difftest [FILE]`: run a test file once with Patch 1 and once with Patch 2 applied, and show each test's outcome under
both (Python 3.8+, inside the container).

The file (default /work/test_diff.py) is copied into the repository at /testbed as <test_dir>/test_difftest.py, so it
sees the repository's conftest files. For each patch, the files that either patch changes are copied from /patch1 or
/patch2 into /testbed, the test runs there (so editable installs import the patched code), and the base files are put
back. Settings come from /difftest/config.json (files, test_dir, runner, timeout); the last result is saved to
/difftest/last_result.json.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CONFIG = json.loads(Path("/difftest/config.json").read_text())
REPO = Path("/testbed")
SHOW = 40


def switch(tree: Path) -> None:
    for f in CONFIG["files"]:
        src, dst = tree / f, REPO / f
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        elif dst.exists():
            dst.unlink()


def run(n: int, test: str) -> tuple:
    out = Path(f"/tmp/difftest_{n}")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    env = dict(os.environ, DT_OUT=str(out), PYTEST_PLUGINS="dt_plugin")
    env["PYTHONPATH"] = "/difftest" + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    switch(Path(f"/patch{n}"))
    try:
        cmd = f"{CONFIG['runner']} -p no:cacheprovider -rA {test}"
        p = subprocess.run(cmd, shell=True, cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=CONFIG["timeout"])  # fmt: skip
        output = p.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as e:
        output = (e.stdout or b"").decode(errors="replace") + f"\nTIMEOUT after {CONFIG['timeout']} s"
    finally:
        switch(Path("/difftest/base"))
    path = out / "outcomes.json"
    return (json.loads(path.read_text()) if path.exists() else {}), output


def main() -> None:
    source = Path(sys.argv[1] if len(sys.argv) > 1 else "/work/test_diff.py")
    if not source.is_file():
        sys.exit(f"difftest: {source} not found")
    test = f"{CONFIG['test_dir']}/test_difftest.py"
    shutil.copy(source, REPO / test)
    try:
        (o1, out1), (o2, out2) = run(1, test), run(2, test)
    finally:
        (REPO / test).unlink()
    ids = sorted(set(o1) | set(o2))
    differing = [t for t in ids if o1.get(t) != o2.get(t)]
    Path("/difftest/last_result.json").write_text(json.dumps(dict(patch1=o1, patch2=o2, differing=differing)))
    width = max([len(t) for t in ids] + [4])
    print(f"difftest: {source} ran as {test} with each patch applied\n")
    print(f"{'test':<{width}}  {'Patch 1':<8}  {'Patch 2':<8}")
    for t in ids:
        print(f"{t:<{width}}  {o1.get(t, '-'):<8}  {o2.get(t, '-'):<8}{'  <- differs' if t in differing else ''}")
    if not ids:
        print("(no test was collected under either patch)")
    elif differing:
        print(f"\n{len(differing)} of {len(ids)} tests have a different outcome under the two patches.")
    else:
        print(f"\nAll {len(ids)} tests have the same outcome under both patches.")
    for n, output in ((1, out1), (2, out2)):
        print(f"\n===== Patch {n} output (last {SHOW} lines) =====")
        print("\n".join(output.splitlines()[-SHOW:]))


if __name__ == "__main__":
    main()
