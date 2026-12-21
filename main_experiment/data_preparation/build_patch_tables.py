"""One row per task with the three patches and whether each resolved the task, before and after evaluation.

    patches_before_evaluation.csv  ami-agent: published patch, leaderboard result
    patches_after_evaluation.csv   ami-agent: normalized patch (as evaluated on our server), final result
Gold and mini-SWE-agent are the same in both (evaluated on our server, unchanged by normalization).

    python main_experiment/data_preparation/build_patch_tables.py      # from the repository root
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "swe-patch-evaluator"))
from swe_patch_evaluator.normalize import normalize  # noqa: E402

B, A = HERE / "before_evaluation", HERE / "after_evaluation"
COLUMNS = ["instance_id", "gold_patch", "gold_resolved", "mini_patch", "mini_resolved", "ami_patch", "ami_resolved"]


def load(path: Path):
    return json.loads(path.read_text())


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, COLUMNS)
        w.writeheader()
        w.writerows(rows)


def main():
    ds = {json.loads(l)["instance_id"]: json.loads(l) for l in (ROOT / "dataset/SWE-bench-Live_lite/lite.jsonl").open()}
    gold_p, mini_p, ami_p = (load(B / r / "preds/preds.json") for r in
                             ("gold_patch", "mini-swe-agent_gpt-6.1-sol", "ami-agent"))
    gold_r = set(load(B / "gold_patch/results/results.json")["success_ids"])
    mini_r = set(load(B / "mini-swe-agent_gpt-6.1-sol/results/results.json")["success_ids"])
    ami_lb = set(load(B / "ami-agent/results/results.json")["resolved_ids"])
    ami_final = set(load(A / "ami-agent/3_final/results.json")["success_ids"])
    before, after = [], []
    for t in sorted(ds):
        common = {"instance_id": t, "gold_patch": gold_p[t]["model_patch"], "gold_resolved": t in gold_r,
                  "mini_patch": mini_p[t]["model_patch"], "mini_resolved": t in mini_r}
        published = ami_p[t]["model_patch"] or ""
        normalized, _ = normalize(published, True, "overlapping", ds[t]["test_patch"])
        before.append(common | {"ami_patch": published, "ami_resolved": t in ami_lb})
        after.append(common | {"ami_patch": normalized, "ami_resolved": t in ami_final})
    write(HERE / "patches_before_evaluation.csv", before)
    write(HERE / "patches_after_evaluation.csv", after)
    changed = sum(b["ami_patch"] != a["ami_patch"] for b, a in zip(before, after))
    print(f"{len(before)} tasks; ami patches changed: {changed}; resolved before (gold, mini, ami) "
          f"{len(gold_r)}, {len(mini_r)}, {len(ami_lb)}; after {len(gold_r)}, {len(mini_r)}, {len(ami_final)}")


if __name__ == "__main__":
    main()
