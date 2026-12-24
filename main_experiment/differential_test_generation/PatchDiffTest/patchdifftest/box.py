"""Containers. DockerBox runs a task image through mini-SWE-agent's DockerEnvironment (the same object the agent uses
in stage 4); LocalBox runs the same commands on this machine, for tests of the container scripts.

Every container gets the helper scripts in /difftest and runs the task's rebuild_cmds once with network access;
stages 3b, 4 and 5 then cut the network before any test or agent runs.
"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from patchdifftest.common import MODULE, task_runner

HELPERS = MODULE / "patchdifftest" / "container"
RUNNING: set[str] = set()  # containers of this process, removed on Ctrl-C
PTH = r"""for d in $(find / \( -path /proc -o -path /sys -o -path /dev \) -prune -o -type d \( -name site-packages -o -name dist-packages \) -print 2>/dev/null); do
echo 'import sys; sys.path.append("/difftest"); import dt_trace' > "$d/difftest.pth"; done"""
APPLY = "(git apply --whitespace=nowarn {diff} || patch --batch --fuzz=5 -p1 -i {diff})"
HISTORY = """cd /testbed && git checkout -q --detach 2>/dev/null; git for-each-ref --format='%(refname)' | while read -r r; do git update-ref -d "$r"; done
for r in $(git remote); do git remote remove "$r"; done
git reflog expire --expire=now --all && git gc -q --prune=now"""
PAIR = """set -e
cd /testbed
git ls-files -z | tar --null -T - -cf /difftest/pristine.tar
mkdir -p /patch1 /patch2 /work /difftest/files/base /difftest/files/1 /difftest/files/2 /difftest/out
for n in 1 2; do
  git ls-files -z | xargs -0 -r cp -a --parents -t /patch$n
  if [ -s /difftest/patch$n.diff ]; then (cd /patch$n && {apply}); fi
done
while read -r f; do
  if [ -e "/testbed/$f" ]; then cp -a --parents "$f" /difftest/files/base/; fi
  for n in 1 2; do if [ -e "/patch$n/$f" ]; then (cd /patch$n && cp -a --parents "$f" /difftest/files/$n/); fi; done
done < /difftest/files.txt
printf '#!/bin/bash\\nexec python3 /difftest/dt_difftest.py "$@"\\n' > /usr/local/bin/difftest
chmod +x /usr/local/bin/difftest
chmod -R a+rwX /difftest /work"""


class DockerBox:
    def __init__(self, image: str, docker: dict, timeout: int):
        """Shell settings (bash -c, BASH_ENV for the image's conda environment, PAGER=cat, ...) come from
        mini-SWE-agent's swebench.yaml, so every stage runs commands as the agent does."""
        import yaml
        from minisweagent.config import get_config_path
        from minisweagent.environments.docker import DockerEnvironment

        shell = yaml.safe_load(get_config_path("swebench.yaml").read_text())["environment"]
        self.env = DockerEnvironment(image=image, cwd="/testbed", timeout=timeout, pull_timeout=docker["pull_timeout"],
                                     container_timeout=f"{timeout + 7200}s",
                                     run_args=["--rm", "--label", "patchdifftest=1", *docker["run_args"]],
                                     env=shell.get("env", {}), interpreter=shell.get("interpreter", ["bash", "-c"]))  # fmt: skip
        RUNNING.add(self.env.container_id)

    def execute(self, command: str, timeout: int | None = None, cwd: str = "/testbed") -> dict:
        return self.env.execute({"command": command}, cwd=cwd, timeout=timeout)

    def _cp(self, src: str, dst: str) -> None:
        p = subprocess.run([self.env.config.executable, "cp", src, dst], capture_output=True, text=True)
        if p.returncode != 0:
            raise RuntimeError(f"docker cp {src} {dst} failed: {p.stderr.strip()}")

    def put(self, src: Path, dst: str) -> None:
        """A file to the path dst; a folder with dst ending in /. : its contents into dst, which is created."""
        if src.is_dir() and dst.endswith("/."):
            self.execute(f"mkdir -p {dst[:-2]}", cwd="/")
            self._cp(f"{src}/.", f"{self.env.container_id}:{dst[:-2]}")
        else:
            self._cp(str(src), f"{self.env.container_id}:{dst}")

    def get(self, src: str, dst: Path) -> None:
        """A file to the path dst; with src ending in /. : the folder's contents into dst."""
        self._cp(f"{self.env.container_id}:{src}", str(dst))

    def disconnect(self) -> None:
        subprocess.run([self.env.config.executable, "network", "disconnect", "bridge", self.env.container_id], capture_output=True)  # fmt: skip

    def cleanup(self) -> None:
        RUNNING.discard(self.env.container_id)
        self.env.cleanup()


def remove_running() -> None:
    if RUNNING:
        subprocess.run(["docker", "rm", "-f", *RUNNING], capture_output=True)
        print(f"removed {len(RUNNING)} containers of this run")
        RUNNING.clear()


class LocalBox:
    """Runs on this machine (as root, with /testbed and /difftest real folders); for tests only."""

    def execute(self, command: str, timeout: int | None = None, cwd: str = "/testbed") -> dict:
        p = subprocess.run(["bash", "-c", command], cwd=cwd, timeout=timeout, capture_output=True, text=True)
        return {"output": p.stdout + p.stderr, "returncode": p.returncode}

    def put(self, src: Path, dst: str) -> None:
        if src.is_dir():  # as docker cp: DIR/. copies the folder's contents
            shutil.copytree(src, dst[:-2] if dst.endswith("/.") else dst, dirs_exist_ok=True)
        else:
            shutil.copy(src, dst)

    def get(self, src: str, dst: Path) -> None:
        if src.endswith("/."):
            shutil.copytree(src[:-2], dst, dirs_exist_ok=True)
        else:
            shutil.copy(src, dst)

    def disconnect(self) -> None:
        pass

    def cleanup(self) -> None:
        pass


def check(result: dict, what: str) -> dict:
    if result["returncode"] != 0:
        raise RuntimeError(f"{what} failed:\n{result['output'][-3000:]}")
    return result


def start(box, row: dict, timeout: int) -> list[dict]:
    """Helper scripts into /difftest, the task's rebuild_cmds, and one `--version` call of its pytest command, all with
    network: runners that manage an environment (uv run, hatch run, pdm run) build it then, and later runs, offline,
    use it (UV_NO_SYNC=1 keeps `uv run` from re-syncing). Returns the log."""
    box.execute("mkdir -p /difftest/out", cwd="/")
    # rebuild_cmds may hand /testbed to another user (runuser tasks); git, run as root, then refuses it as "dubious"
    box.execute("git config --global --add safe.directory '*'", cwd="/")
    box.put(HELPERS, "/difftest/.")
    box.execute(PTH, cwd="/")
    log = [dict(command=c, **box.execute(c, timeout=timeout)) for c in row["rebuild_cmds"]]
    box.execute("git config --global --add safe.directory '*'", cwd="/")  # again, in case rebuild_cmds reset HOME
    warm = f"timeout 1200 {task_runner(row['test_cmds'])} --version"
    return log + [dict(command=warm, **box.execute(warm, timeout=1500))]


def put_files(box, files: dict[str, str], dst: str) -> None:
    """Writes {relative path: text} into dst in the container."""
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in files.items():
            (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(tmp) / name).write_text(text)
        box.put(Path(tmp), f"{dst}/.")


def setup_pair(box, row: dict, diffs: list[str], files: list[str], test_dir: str, runner: str, project: list[str],
               timeout: int) -> list[dict]:  # fmt: skip
    """The pair container of stages 4 and 5 (Design.md, Figure 8): /testbed at the base commit with its history reduced,
    /patch1 and /patch2, /work, and `difftest` with the changed files of each version kept in /difftest/files."""
    log = start(box, row, timeout)
    config = dict(repo="/testbed", store="/difftest", test_dir=test_dir, runner=runner, timeout=timeout, files=files,
                  project=project)  # fmt: skip
    put_files(box, {"patch1.diff": diffs[0], "patch2.diff": diffs[1], "files.txt": "".join(f + "\n" for f in files),
                    "config.json": json.dumps(config, indent=2)}, "/difftest")  # fmt: skip
    check(box.execute(PAIR.format(apply=APPLY.format(diff="/difftest/patch$n.diff")), timeout=timeout), "pair setup")
    box.execute(HISTORY, timeout=timeout)
    box.disconnect()
    return log
