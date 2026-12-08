"""Stage 2, step 2: the developer suite on base and on each variant, with call traces (needs Docker and the
SWE-bench-Live images; no LLM).

python -m minilab.scripts.difftest_devsuite                      # all sample tasks, base + gold + the three agents
python -m minilab.scripts.difftest_devsuite --only amoffat__sh-744 --workers 2

For each task and version, a fresh container of the task image runs the task's test command (`test_cmds[0]`, the whole
suite at base_commit; no gold test_patch). A variant's code diff (Stage 1's `<variant>.code.diff`: source and other
code files, no tests, no docs) is applied first, and every function it modifies gets PatchDiff's trace decorator, so
each test that reaches a modified function leaves its call stack. Results go to
diff_test_generation/dev_suite/<task>/<version>/; finished versions are skipped unless --force.
"""

import concurrent.futures
import gzip
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import pandas as pd
import typer

from minilab.difftest.static import split_diff
from minilab.difftest.trace import HELPERS_DIR, clean_traces, instrument, modified_functions
from minilab.scripts.difftest_stage1 import GOLD, apply, base_file, checkout
from minilab.tasks_agents.data import AGENTS
from minisweagent.environments.docker import DockerEnvironment

app = typer.Typer(add_completion=False)
REPO = "/testbed"
APPLY = "git apply --whitespace=nowarn /tmp/variant.diff || patch --batch --fuzz=5 -p1 -i /tmp/variant.diff"
PTH = r"""for d in $(find / \( -path /proc -o -path /sys -o -path /dev \) -prune -o -type d \( -name site-packages -o -name dist-packages \) -print 2>/dev/null); do
echo 'import sys; sys.path.append("/difftest"); import dt_trace' > "$d/difftest.pth"; done; mkdir -p /difftest/out"""
RUN = "export DT_OUT=/difftest/out PYTEST_PLUGINS=dt_plugin PYTHONPATH=/difftest${{PYTHONPATH:+:$PYTHONPATH}}; timeout {timeout} {cmd}"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def test_command(row: pd.Series) -> str:
    """The task's first test command. `--pytest-args "-rA"` becomes `--pytest-args="-rA"`: argparse (yt-dlp's
    devscripts/run_tests.py) rejects a separate value that starts with "-", so the command as given runs no test."""
    return re.sub(r'--pytest-args "', '--pytest-args="', json.loads(row.test_cmds)[0])


def run_version(
    task: str, row: pd.Series, version: str, diff: str, repo: Path, out: Path, timeout: int, docker_args: list[str]
) -> dict:
    applied_here, after = apply(repo, diff, [f for f in split_diff(diff) if f.endswith(".py")])
    files = [f for f, source in after.items() if source is not None]
    read = lambda p: after[p] if p in after else base_file(repo, p)  # noqa: E731
    funcs = {p: fs for p, fs in modified_functions(diff, read).items() if fs}
    env = DockerEnvironment(image=row.docker_image, cwd=REPO, timeout=600, pull_timeout=3600,
                            container_timeout=f"{timeout + 3600}s", run_args=["--rm", "--network", "none", *docker_args])  # fmt: skip
    docker = lambda *a: subprocess.run([env.config.executable, *a], check=True, capture_output=True)  # noqa: E731
    start = time.time()
    try:
        docker("cp", f"{HELPERS_DIR}/.", f"{env.container_id}:/difftest")
        env.execute({"command": PTH})
        applied, identical, inserted = True, True, {}
        with tempfile.TemporaryDirectory() as tmp:
            if diff.strip():
                (Path(tmp) / "variant.diff").write_text(diff if diff.endswith("\n") else diff + "\n")
                docker("cp", f"{tmp}/variant.diff", f"{env.container_id}:/tmp/variant.diff")
                applied = env.execute({"command": APPLY})["returncode"] == 0
                sums = env.execute({"command": "sha256sum " + " ".join(files)})["output"].split("\n")
                identical = {s.split()[1]: s.split()[0] for s in sums if s.strip()} == {f: sha(after[f]) for f in files}
            for path, fs in funcs.items():
                source, inserted[f"{REPO}/{path}"] = instrument(read(path), fs)
                (Path(tmp) / "file.py").write_text(source)
                docker("cp", f"{tmp}/file.py", f"{env.container_id}:{REPO}/{path}")
            cmd = test_command(row)
            result = env.execute({"command": RUN.format(timeout=timeout, cmd=cmd)}, timeout=timeout + 300)
            docker("cp", f"{env.container_id}:/difftest/out/.", tmp)
            raw = [json.loads(x) for f in Path(tmp).glob("traces.*.jsonl") for x in f.read_text().splitlines()]
            modules = {x for f in Path(tmp).glob("modules.*.txt") for x in f.read_text().splitlines()}
            outcomes = json.loads((Path(tmp) / "outcomes.json").read_text()) if (Path(tmp) / "outcomes.json").exists() else {}  # fmt: skip
    finally:
        env.cleanup()
    traces = clean_traces(raw, REPO, inserted)
    out.mkdir(parents=True, exist_ok=True)
    (out / "outcomes.json").write_text(json.dumps(outcomes, indent=0, sort_keys=True))
    (out / "traces.json.gz").write_bytes(gzip.compress(json.dumps(traces).encode()))
    (out / "modules.txt").write_text(
        "".join(sorted(f"{m[len(REPO) + 1 :]}\n" for m in modules if m.startswith(REPO + "/")))
    )
    (out / "functions.json").write_text(json.dumps({p: [f[0] for f in fs] for p, fs in funcs.items()}, indent=2))
    (out / "run_output.txt").write_text("\n".join(result["output"].splitlines()[-300:]) + "\n")
    meta = dict(task=task, version=version, image=row.docker_image, command=cmd, applied=applied and applied_here,
                patched_identical=identical, returncode=result["returncode"], timed_out=result["returncode"] == 124,
                seconds=round(time.time() - start), tests=len(outcomes),
                **{k: sum(v == k for v in outcomes.values()) for k in ("passed", "failed", "skipped", "error")},
                functions=sum(map(len, funcs.values())), raw_traces=len(raw), traces=len(traces))  # fmt: skip
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


@app.command()
def main(
    sample: Path = typer.Option(Path("diff_test_generation/sampling/3_sample/sample_instances.txt")),
    root: Path = typer.Option(Path("."), help="repository root"),
    stage1: Path = typer.Option(Path("diff_test_generation/stage1"), help="Stage 1 outputs (variant diffs)"),
    out: Path = typer.Option(Path("diff_test_generation/dev_suite"), help="output folder"),
    cache: Path = typer.Option(Path("data/repos"), help="cache of shallow clones at base_commit"),
    only: list[str] = typer.Option([], help="task ids to run (default: the whole sample)"),
    timeout: int = typer.Option(4 * 3600, help="seconds for one run of the suite"),
    workers: int = typer.Option(1, help="containers in parallel"),
    force: bool = typer.Option(False, help="rerun finished versions"),
    docker_arg: list[str] = typer.Option(
        [], help="extra `docker run` argument, repeatable (e.g. --docker-arg=--memory=16g)"
    ),
):
    ids = only or sample.read_text().split()
    ds = pd.read_csv(root / "dataset/SWE-bench-Live_lite/lite.csv").set_index("instance_id")
    jobs = []
    for task in ids:
        row, repo = ds.loc[task], None
        for version in ["base", GOLD, *AGENTS]:
            path = stage1 / "variants" / task / f"{version}.code.diff"
            if version != "base" and not path.exists() or (out / task / version / "meta.json").exists() and not force:
                continue
            repo = repo or checkout(row.repo, row.base_commit, cache)
            jobs.append((task, row, version, path.read_text() if version != "base" else "", repo, out / task / version))
    typer.echo(f"{len(jobs)} runs")
    by_task = {}  # the versions of a task share one clone, so they run one after another
    for job in jobs:
        by_task.setdefault(job[0], []).append(job)

    def run_task(task_jobs):
        for job in task_jobs:
            m = run_version(*job, timeout, docker_arg)
            typer.echo(f"{m['task']} {m['version']}: {m['tests']} tests ({m['passed']} passed, {m['failed']} failed), "
                       f"{m['functions']} functions traced, {m['traces']} traces, {m['seconds']} s")  # fmt: skip

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        list(pool.map(run_task, by_task.values()))
    metas = [json.loads(p.read_text()) for p in sorted(out.glob("*/*/meta.json"))]
    pd.DataFrame(metas).to_csv(out / "runs.csv", index=False)
    typer.echo(f"{len(metas)} runs → {out / 'runs.csv'}")


if __name__ == "__main__":
    app()
