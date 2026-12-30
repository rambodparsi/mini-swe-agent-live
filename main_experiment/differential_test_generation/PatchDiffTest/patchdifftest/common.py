"""Configuration, dataset, output paths and diff helpers shared by the stages."""

import csv
import functools
import json
import re
import subprocess
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[4]
MODULE = Path(__file__).resolve().parents[1]
PATCHES = ("gold", "mini", "ami")
PAIRS = (("gold", "mini"), ("gold", "ami"), ("mini", "ami"))
FILE = re.compile(r"^diff --git a/(\S+) b/(\S+)", re.M)
DOC_SUFFIXES = {".md", ".rst", ".txt", ".adoc"}
DOC_DIRS = {"doc", "docs", "changes", "changelog", "changelog.d", "news", "releasenotes"}
LOCKS = defaultdict(threading.Lock)  # one per cached clone: pairs of a task may run in parallel
DOC_NAMES = re.compile(r"^(changes|changelog|history|news|release|authors|contributors)|\.lock$", re.I)


@dataclass
class Config:
    dataset: Path
    instances: Path
    output: Path
    repo_cache: Path
    agents: dict
    seed: int
    workers: int
    max_targets: int
    max_entry_points_per_function: int
    reruns: int
    reuse_threshold: float
    docker: dict
    agent: dict
    samples_table: Path | None = None
    max_gold_failures: int = 5
    max_jobs_per_task: int = 2
    only: list[str] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path, only: list[str] | None = None) -> "Config":
        raw = yaml.safe_load(path.read_text())
        for key in ("dataset", "instances", "output", "repo_cache", "samples_table"):
            if raw.get(key):
                raw[key] = ROOT / raw[key]
        for agent in raw["agents"].values():
            agent["preds"] = ROOT / agent["preds"]
        return cls(**raw, only=only or [])

    def ids(self) -> list[str]:
        return self.only or self.instances.read_text().split()

    def rows(self, ids: set[str] | None = None) -> dict[str, dict]:
        """Dataset rows of the selected tasks, or of `ids`."""
        ids = ids or set(self.ids())
        return {r["instance_id"]: r for r in map(json.loads, self.dataset.open()) if r["instance_id"] in ids}

    def out(self, *parts: str) -> Path:
        return self.output.joinpath(*parts)


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


csv.field_size_limit(2**31 - 1)  # failed_tests and excluded_tests of a large suite exceed the default


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def split_diff(patch: str) -> dict[str, str]:
    """{path: diff of that file} for a unified git diff (path = the b/ side)."""
    starts = [m.start() for m in FILE.finditer(patch or "")] + [len(patch or "")]
    return {FILE.match(patch[s:e]).group(2): patch[s:e] for s, e in zip(starts, starts[1:])}


def file_kind(path: str) -> str:
    """test, source (.py), doc (docs, changelogs, lock files) or other (non-Python files the program reads)."""
    p = PurePosixPath(path)
    parts = [x.lower() for x in p.parts[:-1]]
    if {"test", "tests", "testing"} & set(parts) or p.name.startswith("test_") or p.name.endswith("_test.py"):
        return "test"
    if p.name == "conftest.py":
        return "test"
    if p.suffix == ".py":
        return "source"
    if p.suffix.lower() in DOC_SUFFIXES or set(parts) & DOC_DIRS or DOC_NAMES.match(p.name):
        return "doc"
    return "other"


def code_patch(patch: str) -> str:
    """What stages 3b, 4 and 5 apply and show: the patch without test files (tests an agent wrote are not developer
    tests) and without documentation files (they do not change behaviour, and a changelog entry would reveal the
    developer's patch)."""
    return "".join(d for f, d in split_diff(patch).items() if file_kind(f) not in ("test", "doc"))


def patch_text(cfg: Config, instance: str, patch: str) -> str:
    return cfg.out("patches", instance, f"{patch}.diff").read_text()


def pairs(cfg: Config) -> list[dict]:
    """The pairs of pairs.csv whose task is selected (the instances file, or --only)."""
    ids = set(cfg.ids())
    return [p for p in read_csv(cfg.out("pairs.csv")) if p["instance_id"] in ids]


def task_runner(test_cmds: list[str]) -> str:
    """runner() of the first test command that runs pytest or an environment's runner; the first command of a few
    tasks only prints a script (`cat ./scripts/test.sh`)."""
    found = [c for c in test_cmds if re.search(r"\bpytest\b|\b(poetry|pdm|uv|hatch) run\b", c)]
    return runner(found[0] if found else test_cmds[0])


def runner(test_cmd: str) -> str:
    """The command that runs pytest in the task's environment, without the task's own pytest options.

    The command text is cut, not re-quoted, so that VAR=value assignments with shell expansions, wrappers and user
    switches stay as they are: `SWE100_FREEZE_DATE=x pytest -rA` -> `SWE100_FREEZE_DATE=x pytest`,
    `runuser -u swebench -- pytest -rA` -> `runuser -u swebench -- pytest`, `hatch run test:unit -rA` ->
    `hatch run test:python -m pytest`; `python -m pytest` after the assignments when the command names no pytest."""
    if m := re.search(r"(?:^|\s)((?:python3? -m )?pytest)(?=\s|$)", test_cmd):
        return test_cmd[: m.end(1)]
    if m := re.search(r"(?:^|\s)((?:poetry|pdm|uv) run)\s", test_cmd):
        return test_cmd[: m.end(1)] + " python -m pytest"
    if m := re.search(r"(?:^|\s)hatch run (\S+?):\S+", test_cmd):
        return test_cmd[: m.start(1)] + m.group(1) + ":python -m pytest"
    env = re.match(r"^(?:\w+=(?:\"[^\"]*\"|'[^']*'|\S+)\s+)*", test_cmd).group(0)
    return env + "python -m pytest"


def git(repo: Path, *args: str, check: bool = True) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check).stdout


def checkout(cfg: Config, row: dict) -> Path:
    """Shallow clone of the task's base_commit, cached; returns a clean working tree."""
    path = cfg.repo_cache / f"{row['repo'].replace('/', '__')}@{row['base_commit'][:12]}"
    with LOCKS[str(path)]:
        return _checkout(path, row)


def _checkout(path: Path, row: dict) -> Path:
    if not (path / ".git").exists():
        path.mkdir(parents=True, exist_ok=True)
        git(path, "init", "-q")
        git(path, "fetch", "-q", "--depth", "1", f"https://github.com/{row['repo']}.git", row["base_commit"])
        git(path, "checkout", "-q", "FETCH_HEAD")
    git(path, "reset", "-q", "--hard")
    git(path, "clean", "-qfd")
    return path


@functools.lru_cache(maxsize=4096)
def base_file(repo: Path, path: str) -> str | None:
    """A file at base_commit (the clone's HEAD, which never moves); cached."""
    r = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def apply(repo: Path, diff: str) -> dict[str, str | None] | None:
    """Applies a diff to the clean tree (git apply, then patch with fuzz, as the SWE-bench harness does) and returns
    {file: content after the diff (None if deleted)}; None if it does not apply. The tree is reset afterwards."""
    if not diff.strip():
        return {}
    with LOCKS[str(repo)]:
        return _apply(repo, diff)


def _apply(repo: Path, diff: str) -> dict[str, str | None] | None:
    files = list(split_diff(diff))
    path = repo / ".patchdifftest.diff"
    path.write_text(diff if diff.endswith("\n") else diff + "\n")
    commands = (["git", "apply", "--whitespace=nowarn", path.name], ["patch", "--batch", "--fuzz=5", "-p1", "-i", path.name])
    ok = any(subprocess.run(c, cwd=repo, capture_output=True).returncode == 0 for c in commands)
    after = {f: (repo / f).read_text(errors="replace") if (repo / f).exists() else None for f in files} if ok else None
    path.unlink()
    git(repo, "reset", "-q", "--hard")
    git(repo, "clean", "-qfd")
    return after


def project_modules(repo: Path) -> list[str]:
    """Top-level importable names of the project: packages and modules at the root or under src/, not tests."""
    names = set()
    for top in (repo, repo / "src"):
        for p in top.iterdir() if top.is_dir() else ():
            if p.name.startswith((".", "_")) or file_kind(p.name + "/x.py") == "test":
                continue
            if p.is_dir() and (p / "__init__.py").exists() or p.suffix == ".py" and p.name not in ("setup.py", "conftest.py", "noxfile.py"):
                names.add(p.stem)
    return sorted(names)
