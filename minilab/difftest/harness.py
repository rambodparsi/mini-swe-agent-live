"""The container for one pair: /testbed (base, untouched), /patch1 and /patch2 (the repository's tracked files with each
patch applied), /work (the agent's folder) and the `difftest` command (container/dt_difftest.py)."""

import json
import shlex
import subprocess
import tempfile
from pathlib import Path

from minilab.difftest.static import split_diff
from minilab.difftest.trace import HELPERS_DIR
from minisweagent.environments.docker import DockerEnvironment

PTH = r"""for d in $(find / \( -path /proc -o -path /sys -o -path /dev \) -prune -o -type d \( -name site-packages -o -name dist-packages \) -print 2>/dev/null); do
echo 'import sys; sys.path.append("/difftest"); import dt_trace' > "$d/difftest.pth"; done"""
SETUP = """set -e
mkdir -p /patch1 /patch2 /work /difftest/base /difftest/out
for n in 1 2; do
  if git -C /testbed rev-parse --git-dir >/dev/null 2>&1; then
    (cd /testbed && git ls-files -z | xargs -0 -r cp -a --parents -t /patch$n)
  else
    cp -a /testbed/. /patch$n
  fi
  (cd /patch$n && (git apply --whitespace=nowarn /difftest/patch$n.diff || patch --batch --fuzz=5 -p1 -i /difftest/patch$n.diff))
done
cd /testbed
while read -r f; do if [ -e "$f" ]; then cp -a --parents "$f" /difftest/base/; fi; done < /difftest/files.txt
printf '#!/bin/bash\\nexec python3 /difftest/dt_difftest.py "$@"\\n' > /usr/local/bin/difftest
chmod +x /usr/local/bin/difftest"""


def runner(test_cmd: str) -> str:
    """The pytest part of a test command (`pdm run pytest -rA` → `pdm run pytest`); `python3 -m pytest` if none."""
    words = shlex.split(test_cmd)
    return shlex.join(words[: words.index("pytest") + 1]) if "pytest" in words else "python3 -m pytest"


def docker(env: DockerEnvironment, *args: str) -> None:
    subprocess.run([env.config.executable, *args], check=True, capture_output=True)


def setup(env: DockerEnvironment, diffs: list[str], test_dir: str, test_cmd: str, timeout: int) -> None:
    files = sorted(set(split_diff(diffs[0])) | set(split_diff(diffs[1])))
    config = dict(files=files, test_dir=test_dir, runner=runner(test_cmd), timeout=timeout)
    with tempfile.TemporaryDirectory() as tmp:
        for n, d in enumerate(diffs, 1):
            (Path(tmp) / f"patch{n}.diff").write_text(d if d.endswith("\n") else d + "\n")
        (Path(tmp) / "files.txt").write_text("".join(f + "\n" for f in files))
        (Path(tmp) / "config.json").write_text(json.dumps(config, indent=2))
        docker(env, "cp", f"{HELPERS_DIR}/.", f"{env.container_id}:/difftest")
        docker(env, "cp", f"{tmp}/.", f"{env.container_id}:/difftest")
    for command in (PTH, SETUP):
        if (r := env.execute({"command": command}, cwd="/"))["returncode"] != 0:
            raise RuntimeError(f"container setup failed:\n{r['output'][-2000:]}")


def pair_result(result: dict | None) -> str:
    """differs: some test (or the file's import) has another outcome under the two patches; same: tests ran, all alike;
    error: no test ran under either patch."""
    if not result or {*result["patch1"].values(), *result["patch2"].values()} <= {"error"}:
        return "error"
    return "differs" if result["differing"] else "same"
