"""Export a full run in the layout of the SWE-bench-Live leaderboard submissions.

python -m minilab.scripts.export_run runs/full_runs/full_run_b0_gpt-6.1-sol agent_runs/mini-swe-agent_gpt-6.1-sol

writes <out>/preds/preds.json (all patches), <out>/trajs/<task>.traj.json (one per task),
<out>/results/results.json (agent patches) and <out>/results/gold_results.json (gold patches), both in the format of
the SWE-bench-Live evaluator's results.json, and <out>/README.md. Evaluator logs are not exported.
"""

import json
import re
import shutil
from pathlib import Path

import typer

app = typer.Typer(add_completion=False)
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{20,}")


def results(tasks: list[str], patches: dict[str, str], eval_dir: Path) -> dict:
    """The evaluator's results.json format; a stopped evaluation (timeout) counts as error, a missing one as incomplete."""
    r = {
        "submitted": len(tasks),
        "submitted_ids": tasks,
        "empty_patch_ids": [t for t in tasks if not patches[t].strip()],
    }
    r |= {"success_ids": [], "failure_ids": [], "error_ids": [], "incomplete_ids": []}
    for t in tasks:
        report = eval_dir / t / "report.json"
        if not patches[t].strip():
            continue
        if report.exists():
            r["success_ids" if json.loads(report.read_text()).get("resolved") else "failure_ids"].append(t)
        else:
            r["error_ids" if (eval_dir / t / "timeout.json").exists() else "incomplete_ids"].append(t)
    r["empty_patch"] = len(r["empty_patch_ids"])
    return r | {k: len(r[f"{k}_ids"]) for k in ["success", "failure", "error", "incomplete"]}


@app.command()
def main(
    run: Path = typer.Argument(..., help="Full-run folder"), out: Path = typer.Argument(..., help="Export folder")
) -> None:
    manifest = json.loads((run / "full_run.json").read_text())
    preds = json.loads((run / "preds.json").read_text())
    tasks = sorted(preds)
    if out.exists():
        raise SystemExit(f"{out} exists; remove it first to export again")
    trajs = {t: sorted((run / t).glob("**/*.traj.json")) for t in tasks}
    if missing := [t for t in tasks if not trajs[t]]:
        raise SystemExit(f"No trajectory for {len(missing)} tasks, e.g. {missing[:3]}")
    if leaks := [p for p in [run / "preds.json", *(p[0] for p in trajs.values())] if SECRET.search(p.read_text())]:
        raise SystemExit(f"Possible API key in {leaks[:3]}; not exporting")

    (out / "preds").mkdir(parents=True)
    (out / "trajs").mkdir()
    (out / "results").mkdir()
    shutil.copy(run / "preds.json", out / "preds" / "preds.json")
    for t in tasks:
        shutil.copy(trajs[t][0], out / "trajs" / f"{t}.traj.json")
    patches = {t: preds[t].get("model_patch") or "" for t in tasks}
    agent = results(tasks, patches, run / "eval")
    gold = results(tasks, dict.fromkeys(tasks, "gold"), run / "eval_gold")
    (out / "results" / "results.json").write_text(json.dumps(agent, indent=2))
    (out / "results" / "gold_results.json").write_text(json.dumps(gold, indent=2))

    solvable = set(gold["success_ids"])
    provenance = json.loads((run / "provenance.json").read_text()) if (run / "provenance.json").exists() else {}
    (out / "README.md").write_text(
        f"""# {out.name}

mini-SWE-agent (this repository, `minilab` full run `{manifest["name"]}`) with model `{manifest["model"]}` on
SWE-bench-Live **{manifest["split"]}**: {len(tasks)} tasks, one attempt each.

| | |
|---|---|
| Resolved | **{agent["success"]}/{len(tasks)} ({100 * agent["success"] / len(tasks):.1f}%)** |
| Failed / empty patch / evaluation stopped (timeout) / not evaluated | {agent["failure"]} / {agent["empty_patch"]} / {agent["error"]} / {agent["incomplete"]} |
| Gold patch passes on the evaluation machine | {gold["success"]}/{len(tasks)} (fails {gold["failure"]}, timeout {gold["error"]}, not evaluated {gold["incomplete"]}) |
| Resolved among tasks whose gold patch passes | **{len(solvable & set(agent["success_ids"]))}/{len(solvable)} ({100 * len(solvable & set(agent["success_ids"])) / max(len(solvable), 1):.1f}%)** |

- `preds/preds.json`: the patch of every task.
- `trajs/<task>.traj.json`: the full trajectory of every task (every model message, command and output).
- `results/results.json`: evaluation of the patches, in the format of the SWE-bench-Live evaluator's `results.json`
  (`success_ids` = resolved; `error_ids` = evaluation stopped after the time limit).
- `results/gold_results.json`: the same for the dataset's gold patches on the same machine. A task whose gold patch
  fails there (e.g. tests that need the internet) cannot be resolved on that machine by any agent.

Config files: `{" ".join(manifest["config_spec"])}`. Task order: random, seed {manifest["seed"]}. Created
{manifest["created"]}. Code: commit `{provenance.get("git_commit", "")[:12]}`; dataset revision
`{provenance.get("dataset_revision", "")}`.
Not exported: the evaluator's raw test logs (`post_patch_log.txt`, up to 59 MB each) and the run's own log files.
"""
    )
    print(f"{out}: {len(tasks)} tasks · resolved {agent['success']} · gold passes {gold['success']}")


if __name__ == "__main__":
    app()
