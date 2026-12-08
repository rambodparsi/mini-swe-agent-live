"""Stage 2, step 3: the test-writing agent on each testable pair, in both experiments (Docker and the LLM).

python -m minilab.scripts.difftest_agent --pair amoffat__sh-744/gold__mini --pair pvlib__pvlib-python-2249/gold__mini
python -m minilab.scripts.difftest_agent --workers 4          # every pair with a prompt, both experiments

One run = one pair in one experiment. A container of the task image gets /patch1, /patch2, /work and `difftest`
(minilab/difftest/harness.py); mini-SWE-agent (minilab/configs/difftest.yaml) gets PatchDiff's system prompt and the
pair's prompt from diff_test_generation/prompts/ plus the instructions on the environment, and finishes with
/work/test_diff.py or NO_DIFFERENCE_FOUND. A submitted test file is then run again with `difftest` in a fresh container:
`agent_verdict` is what the agent said, `pair_result` what the rerun shows. Output per run in
diff_test_generation/<experiment>/<task>/<pair>/ (trajectory.json, work/, validation.txt, validation.json,
result.json) and all runs in diff_test_generation/<experiment>/runs.csv; finished runs are skipped unless --force.
"""

import concurrent.futures
import json
import shutil
import time
from pathlib import Path

import pandas as pd
import typer
import yaml

from minilab.difftest.harness import docker, pair_result, runner, setup
from minilab.scripts.difftest_devsuite import test_command
from minisweagent.agents.default import DefaultAgent
from minisweagent.config import get_config_path
from minisweagent.environments.docker import DockerEnvironment
from minisweagent.models import get_model
from minisweagent.utils.serialize import recursive_merge

app = typer.Typer(add_completion=False)
EXPERIMENTS = ["PatchDiff_exp", "NoDevTest_exp"]
CONFIGS = Path(__file__).parents[1] / "configs"


def load_config(path: Path) -> dict:
    files = [get_config_path("swebench.yaml"), CONFIGS / "swelive.yaml", path]
    return recursive_merge(*(yaml.safe_load(f.read_text()) for f in files))


def container(config: dict, image: str, docker_args: list[str]) -> DockerEnvironment:
    env = {k: v for k, v in config["environment"].items() if k != "environment_class"}
    return DockerEnvironment(**env | dict(image=image, run_args=[*env.get("run_args", []), *docker_args]))


def validate(config, row, diffs, test_dir, test_file: Path, out: Path, docker_args) -> dict | None:
    """Runs the submitted test file with `difftest` in a fresh container."""
    env = container(config, row.docker_image, docker_args)
    try:
        setup(env, diffs, test_dir, test_command(row), config["difftest"]["timeout"])
        docker(env, "cp", str(test_file), f"{env.container_id}:/work/test_diff.py")
        (out / "validation.txt").write_text(env.execute({"command": "difftest 2>&1"})["output"])
        docker(env, "cp", f"{env.container_id}:/difftest/last_result.json", str(out / "validation.json"))
    finally:
        env.cleanup()
    return json.loads((out / "validation.json").read_text())


def run(job: tuple, config: dict, system: str, docker_args: list[str]) -> dict:
    meta, experiment, row, diffs, prompt, out = job
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    test_dir, start, agent, info = meta.get("test_dir") or "tests", time.time(), None, {}
    env = container(config, row.docker_image, docker_args)
    try:
        setup(env, diffs, test_dir, test_command(row), config["difftest"]["timeout"])
        agent = DefaultAgent(
            get_model(config=config["model"]), env, **config["agent"], output_path=out / "trajectory.json"
        )
        try:
            info = agent.run(task=prompt, system=system, test_dir=test_dir, runner=runner(test_command(row)))
        except Exception as e:  # keep the other runs going; the trajectory holds the traceback
            info = {"exit_status": type(e).__name__, "submission": ""}
        docker(env, "cp", f"{env.container_id}:/work/.", str(out / "work"))
    finally:
        env.cleanup()
    submission = info.get("submission", "")
    verdict = "no_difference" if "NO_DIFFERENCE_FOUND" in submission else "test" if info.get("exit_status") == "Submitted" else "unfinished"  # fmt: skip
    test_file = out / "work" / "test_diff.py"
    result = validate(config, row, diffs, test_dir, test_file, out, docker_args) if test_file.exists() else None
    summary = dict(
        task=meta["task"], pair=meta["pair"], experiment=experiment, patch_1=meta["patch_1"], patch_2=meta["patch_2"],
        target=meta.get("target"), no_target=meta.get("no_target"), test_dir=test_dir,
        model=config["model"]["model_name"], cost_limit=config["agent"]["cost_limit"],
        step_limit=config["agent"]["step_limit"], prompt_version=config["prompt_version"],
        exit_status=info.get("exit_status", "SetupError"), agent_verdict=verdict,
        reason=submission.split("NO_DIFFERENCE_FOUND:", 1)[1].strip() if verdict == "no_difference" else "",
        cost=round(agent.cost, 4) if agent else 0.0, steps=agent.n_calls if agent else 0,
        seconds=round(time.time() - start), test_file=test_file.exists(), pair_result=pair_result(result),
        tests=len(set(result["patch1"]) | set(result["patch2"])) if result else 0,
        differing=len(result["differing"]) if result else 0,
    )  # fmt: skip
    (out / "result.json").write_text(json.dumps(summary, indent=2))
    return summary


@app.command()
def main(
    root: Path = typer.Option(Path("."), help="repository root"),
    prompts: Path = typer.Option(Path("diff_test_generation/prompts")),
    stage1: Path = typer.Option(Path("diff_test_generation/stage1")),
    out: Path = typer.Option(Path("diff_test_generation"), help="runs go to <out>/<experiment>/"),
    config_path: Path = typer.Option(CONFIGS / "difftest.yaml", "--config"),
    experiment: list[str] = typer.Option(EXPERIMENTS, help="experiments to run (repeatable)"),
    pair: list[str] = typer.Option([], help="<task>/<a>__<b> to run (repeatable; default: all pairs)"),
    workers: int = typer.Option(1, help="runs in parallel"),
    force: bool = typer.Option(False, help="rerun finished runs"),
    docker_arg: list[str] = typer.Option([], help="extra `docker run` argument (repeatable)"),
):
    config, system = load_config(config_path), (prompts / "system.txt").read_text()
    ds = pd.read_csv(root / "dataset/SWE-bench-Live_lite/lite.csv").set_index("instance_id")
    jobs = []
    for meta_path in sorted(prompts.glob("*/*/meta.json")):
        meta, name = json.loads(meta_path.read_text()), f"{meta_path.parent.parent.name}/{meta_path.parent.name}"
        diffs = [(stage1 / "variants" / meta["task"] / f"{v}.code.diff").read_text() for v in (meta["patch_1"], meta["patch_2"])]  # fmt: skip
        for exp in experiment:
            path, folder = meta_path.parent / f"{exp}.txt", out / exp / name
            if (pair and name not in pair) or not path.exists() or ((folder / "result.json").exists() and not force):
                continue
            jobs.append((meta, exp, ds.loc[meta["task"]], diffs, path.read_text(), folder))
    typer.echo(f"{len(jobs)} runs")

    def one(job):
        s = run(job, config, system, docker_arg)
        typer.echo(f"{s['experiment']} {s['task']} {s['pair']}: {s['agent_verdict']} ({s['exit_status']}), "
                   f"rerun {s['pair_result']}, ${s['cost']}, {s['steps']} steps")  # fmt: skip

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, jobs))
    for exp in experiment:
        rows = [json.loads(p.read_text()) for p in sorted((out / exp).glob("*/*/result.json"))]
        if rows:
            pd.DataFrame(rows).to_csv(out / exp / "runs.csv", index=False)
            typer.echo(f"{exp}: {len(rows)} runs → {out / exp / 'runs.csv'}")


if __name__ == "__main__":
    app()
