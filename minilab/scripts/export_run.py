"""Export a full run in the layout of the SWE-bench-Live leaderboard submissions.

python -m minilab.scripts.export_run runs/full_runs/full_run_b0_gpt-6.1-sol agent_runs/mini-swe-agent_gpt-6.1-sol

writes <out>/preds/preds.json (all patches), <out>/trajs/<task>.traj.json (one per task), <out>/results/results.json
(format of the SWE-bench-Live evaluator's results.json) and <out>/README.md; and the same for the dataset's gold
patches, without trajs/, to --gold-out (default: agent_runs/gold_patch). Evaluator logs are not exported.
"""

import json
import re
import shutil
from pathlib import Path

import typer

from minilab.core.full_run import load_rows

app = typer.Typer(add_completion=False)
# an OpenAI-style key: "sk-" at the start of a token (not the end of words like "task-" or "disk-"), key-length
SECRET = re.compile(r"(?<![A-Za-z0-9_-])sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{32,}")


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
    run: Path = typer.Argument(..., help="Full-run folder"),
    out: Path = typer.Argument(..., help="Export folder"),
    gold_out: Path | None = typer.Option(
        None, "--gold-out", help="Gold-patch export folder (default: <out>/../gold_patch)"
    ),
) -> None:
    manifest = json.loads((run / "full_run.json").read_text())
    preds = json.loads((run / "preds.json").read_text())
    tasks = sorted(preds)
    gold_out = gold_out or out.parent / "gold_patch"
    if existing := [d for d in (out, gold_out) if d.exists()]:
        raise SystemExit(f"{existing[0]} exists; remove it first to export again (or use --gold-out)")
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
    rows = load_rows(manifest)
    (gold_out / "preds").mkdir(parents=True)
    (gold_out / "results").mkdir()
    gold_preds = {t: {"instance_id": t, "model_name_or_path": "gold", "model_patch": rows[t]["patch"]} for t in tasks}
    (gold_out / "preds" / "preds.json").write_text(json.dumps(gold_preds, indent=2))
    (gold_out / "results" / "results.json").write_text(json.dumps(gold, indent=2))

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
- The gold patches, evaluated on the same machine in the same run, are in [`../{gold_out.name}`](../{gold_out.name}).
  A task whose gold patch fails there (e.g. tests that need the internet) cannot be resolved there by any agent.

Config files: `{" ".join(manifest["config_spec"])}`. Task order: random, seed {manifest["seed"]}. Created
{manifest["created"]}. Code: commit `{provenance.get("git_commit", "")[:12]}`; dataset revision
`{provenance.get("dataset_revision", "")}`.
Not exported: the evaluator's raw test logs (`post_patch_log.txt`, up to 59 MB each) and the run's own log files.
"""
    )
    (gold_out / "README.md").write_text(
        f"""# {gold_out.name}

The dataset's gold (reference) patches for SWE-bench-Live **{manifest["split"]}**, evaluated on the machine and in
the run that produced [`../{out.name}`](../{out.name}) (full run `{manifest["name"]}`), right after each agent patch
and in the same Docker image. There are no trajectories: a gold patch is not made by an agent.

| | |
|---|---|
| Gold patch passes | **{gold["success"]}/{len(tasks)}** |
| Fails / evaluation stopped (timeout) / not evaluated | {gold["failure"]} / {gold["error"]} / {gold["incomplete"]} |

A failing gold patch means the task's tests do not pass on this machine even with the reference fix (e.g. tests that
need the internet), so no agent can resolve that task here. `results/results.json` uses the format of the
SWE-bench-Live evaluator. Dataset revision `{provenance.get("dataset_revision", "")}`.
"""
    )
    print(f"{out}: {len(tasks)} tasks · resolved {agent['success']} · gold passes {gold['success']} → {gold_out}")


if __name__ == "__main__":
    app()
