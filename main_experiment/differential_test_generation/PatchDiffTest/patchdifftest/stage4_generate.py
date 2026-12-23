"""Stage 4, Generate (Docker + LLM): mini-SWE-agent writes the tests of one pair in the pair container (Design.md,
Figure 8). Writes generation/<instance_id>/<pair>/ (prompt.txt, analysis.md, test_diff.py, target_report.json,
trajectory.json) and runs.csv."""

import concurrent.futures
import json
import re
import shutil
import time

import yaml
from jinja2 import StrictUndefined, Template

from patchdifftest.box import DockerBox, setup_pair
from patchdifftest.common import (MODULE, Config, checkout, code_patch, pairs, patch_text, project_modules, read_csv,
                                  runner, split_diff, write_csv)  # fmt: skip

WORK_FILES = ("analysis.md", "test_diff.py", "target_report.json")


def pair_inputs(cfg: Config, row: dict, pair: dict) -> dict:
    """What a pair container needs: both code patches, the files they change, the test folder, the pytest command and
    the project's module names; plus the prompt context of stage 3."""
    instance = row["instance_id"]
    diffs = [code_patch(patch_text(cfg, instance, pair[k])) for k in ("patch_1", "patch_2")]
    context = json.loads(cfg.out("devsuite", instance, pair["pair"], "context.json").read_text())
    return dict(diffs=diffs, files=sorted(set(split_diff(diffs[0])) | set(split_diff(diffs[1]))),
                test_dir=context["test_dir"], runner=runner(row["test_cmds"][0]),
                project=project_modules(checkout(cfg, row)), context=context)  # fmt: skip


def render(cfg: Config, inputs: dict) -> tuple[str, str]:
    """(system message, first user message) from prompts/<prompt_version>/."""
    folder = MODULE / "prompts" / cfg.agent["prompt_version"]
    lines = re.compile(r", line \d+")
    targets = [dict(t, same_trace=bool(t["trace_1"] and t["trace_2"] and lines.sub("", t["trace_1"]) == lines.sub("", t["trace_2"])))
               for t in inputs["context"]["targets"]]  # fmt: skip
    values = dict(targets=targets, examples=[t for t in targets if t["example"]], patch_1=inputs["diffs"][0].strip(),
                  patch_2=inputs["diffs"][1].strip(), test_dir=inputs["test_dir"], runner=inputs["runner"],
                  project_example=(inputs["project"] or ["package"])[0] + ".module")  # fmt: skip
    return tuple(Template((folder / f"{n}.j2").read_text(), undefined=StrictUndefined).render(**values).strip() + "\n"
                 for n in ("system", "instance"))  # fmt: skip


def agent_config(cfg: Config) -> dict:
    """mini-SWE-agent's SWE-bench config (observation and format templates) with this module's settings."""
    from minisweagent.config import get_config_path

    base = yaml.safe_load(get_config_path("swebench.yaml").read_text())
    a = cfg.agent
    base["agent"] |= dict(system_template="{{ system }}", instance_template="{{ task }}", step_limit=a["step_limit"],
                          cost_limit=a["cost_limit"], wall_time_limit_seconds=a["wall_time_limit_seconds"])  # fmt: skip
    base["model"] = dict(base.get("model", {}), model_name=a["model"], model_kwargs=a["model_kwargs"])
    return base


def generate(cfg: Config, row: dict, pair: dict) -> dict:
    from minisweagent.agents.default import DefaultAgent
    from minisweagent.models import get_model

    instance, out = row["instance_id"], cfg.out("generation", row["instance_id"], pair["pair"])
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    inputs = pair_inputs(cfg, row, pair)
    system, prompt = render(cfg, inputs)
    (out / "prompt.txt").write_text(f"=== system ===\n{system}\n=== user ===\n{prompt}")
    config, start, agent, info = agent_config(cfg), time.time(), None, {}
    box = DockerBox(row["docker_image"], cfg.docker, cfg.agent["command_timeout"])
    try:
        setup_pair(box, row, inputs["diffs"], inputs["files"], inputs["test_dir"], inputs["runner"], inputs["project"],
                   cfg.docker["test_timeout"])  # fmt: skip
        box.env.config.cwd = "/work"
        agent = DefaultAgent(get_model(config=config["model"]), box.env, **config["agent"], output_path=out / "trajectory.json")  # fmt: skip
        try:
            info = agent.run(task=prompt, system=system)
        except Exception as e:  # the other pairs go on; the trajectory holds the error
            info = {"exit_status": type(e).__name__, "submission": ""}
        for name in WORK_FILES:
            if box.execute(f"test -f /work/{name}", cwd="/")["returncode"] == 0:
                box.get(f"/work/{name}", out / name)
    finally:
        box.cleanup()
    submission = info.get("submission", "")
    verdict = ("no_difference" if "NO_DIFFERENCE_FOUND" in submission else "tests" if "TESTS_SUBMITTED" in submission
               else "unfinished")  # fmt: skip
    return dict(instance_id=instance, pair=pair["pair"], verdict=verdict, exit_status=info.get("exit_status", ""),
                steps=agent.n_calls if agent else 0, cost=round(agent.cost, 4) if agent else 0.0,
                seconds=round(time.time() - start), prompt_version=cfg.agent["prompt_version"], model=cfg.agent["model"],
                decoding=json.dumps(cfg.agent["model_kwargs"]))  # fmt: skip


def run(cfg: Config, workers: int = 1, force: bool = False, prompts_only: bool = False) -> None:
    rows = cfg.rows()
    roles = {(r["instance_id"], r["pair"]): r["role"] for r in read_csv(cfg.out("roles.csv"))}
    todo = [p for p in pairs(cfg) if force or not cfg.out("generation", p["instance_id"], p["pair"], "result.json").exists()]
    if prompts_only:
        for p in todo:
            out = cfg.out("generation", p["instance_id"], p["pair"])
            out.mkdir(parents=True, exist_ok=True)
            system, prompt = render(cfg, pair_inputs(cfg, rows[p["instance_id"]], p))
            (out / "prompt.txt").write_text(f"=== system ===\n{system}\n=== user ===\n{prompt}")
        print(f"stage 4: {len(todo)} prompts written")
        return

    def one(p):
        result = generate(cfg, rows[p["instance_id"]], p)
        cfg.out("generation", p["instance_id"], p["pair"], "result.json").write_text(json.dumps(result, indent=2))
        print(f"stage 4: {p['instance_id']} {p['pair']} ({roles.get((p['instance_id'], p['pair']))}): "
              f"{result['verdict']}, {result['steps']} steps, ${result['cost']}")  # fmt: skip

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, todo))
    results = [json.loads(f.read_text()) for f in sorted(cfg.out("generation").glob("*/*/result.json"))]
    write_csv(cfg.out("runs.csv"), results, ["instance_id", "pair", "verdict", "exit_status", "steps", "cost", "seconds",
                                             "prompt_version", "model", "decoding"])  # fmt: skip
