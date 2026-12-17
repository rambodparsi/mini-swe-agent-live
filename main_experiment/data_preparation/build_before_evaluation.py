"""Build main_experiment/data_preparation/before_evaluation/ from agent_runs/.

Copies the patches and results of the gold patch, mini-SWE-agent and ami-agent unchanged, prepares the
evaluation input for ami-agent and lists every problem found in ami-agent's files.

    python main_experiment/data_preparation/build_before_evaluation.py      # run from the repository root
"""
import csv
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "agent_runs"
OUT = Path(__file__).resolve().parent / "before_evaluation"
RUNS = ["gold_patch", "mini-swe-agent_gpt-6.1-sol", "ami-agent"]
DATASET = ROOT / "dataset" / "SWE-bench-Live_lite" / "lite.jsonl"


def load(path):
    with open(path) as f:
        return json.load(f)


def main():
    task_ids = {json.loads(line)["instance_id"] for line in open(DATASET)}

    # 1. Copy preds/ and results/ (and the run README where one exists), unchanged.
    for run in RUNS:
        for sub in ["preds", "results"]:
            dst = OUT / run / sub
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(SRC / run / sub, dst)
        if (SRC / run / "README.md").exists():
            shutil.copy2(SRC / run / "README.md", OUT / run / "README_original.md")

    # 2. Evaluation input for ami-agent: all 300 patches, unchanged (evaluate.sh expects <run>/preds.json).
    (OUT / "ami_eval_input").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / "ami-agent" / "preds" / "preds.json", OUT / "ami_eval_input" / "preds.json")

    # 3. Problems in ami-agent's files.
    gold = load(SRC / "gold_patch" / "results" / "results.json")
    gold_pass = set(gold["success_ids"])
    res = load(SRC / "ami-agent" / "results" / "results.json")
    preds = load(SRC / "ami-agent" / "preds" / "preds.json")
    resolved, error = set(res["resolved_ids"]), set(res["error_ids"])
    empty, incomplete = set(res["empty_patch_ids"]), set(res["incomplete_ids"])
    trajs = {p.name.removesuffix(".json") for p in (SRC / "ami-agent" / "trajs").glob("*.json")}
    no_traj = task_ids - trajs
    empty_in_preds = {i for i, v in preds.items() if not (v.get("model_patch") or "").strip()}
    assert empty_in_preds == empty, "empty patches in preds.json and results.json disagree"

    problems = []
    for i in sorted(resolved & error):
        problems.append((i, "resolved_and_error", "listed in both resolved_ids and error_ids"))
    for i in sorted(resolved & empty):
        problems.append((i, "resolved_but_empty_patch", "empty patch listed as resolved"))
    for i in sorted(empty):
        problems.append((i, "empty_patch", "model_patch is empty"))
    for i in sorted(error):
        problems.append((i, "error", "listed in error_ids"))
    for i in sorted(incomplete):
        problems.append((i, "incomplete", "listed in incomplete_ids (not completed by the evaluator)"))
    for i in sorted(no_traj):
        problems.append((i, "no_trajectory", "no trajectory file in trajs/"))
    for i in sorted(resolved - gold_pass):
        problems.append((i, "resolved_where_gold_fails",
                         "resolved on the leaderboard although the gold patch fails on our server"))

    with open(OUT / "ami_problems.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance_id", "problem", "detail", "gold_passes_on_our_server"])
        for i, p, d in problems:
            w.writerow([i, p, d, i in gold_pass])

    # 4. Per-task outcome table of the three runs as originally reported.
    mini = load(SRC / "mini-swe-agent_gpt-6.1-sol" / "results" / "results.json")
    with open(OUT / "original_outcomes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance_id", "gold_passes", "mini_resolved", "ami_resolved_reported",
                    "ami_empty_patch", "ami_error", "ami_incomplete", "ami_has_trajectory"])
        for i in sorted(task_ids):
            w.writerow([i, i in gold_pass, i in set(mini["success_ids"]), i in resolved,
                        i in empty, i in error, i in incomplete, i not in no_traj])

    counts = {}
    for _, p, _ in problems:
        counts[p] = counts.get(p, 0) + 1
    print("ami problems:", counts)


if __name__ == "__main__":
    main()
