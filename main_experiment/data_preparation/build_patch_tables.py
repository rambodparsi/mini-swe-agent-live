"""One row per task: whether the gold patch, ami-agent and mini-SWE-agent resolved it, before and after evaluation.

    patches_before_evaluation.csv  ami-agent: leaderboard result
    patches_after_evaluation.csv   ami-agent: final result on our server (normalized patches)
Gold and mini-SWE-agent are the same in both (evaluated on our server, unchanged by normalization).

    python main_experiment/data_preparation/build_patch_tables.py      # from the repository root
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
B, A = HERE / "before_evaluation", HERE / "after_evaluation"


def ids(path: Path, key: str = "success_ids") -> set[str]:
    return set(json.loads(path.read_text())[key])


def write(path: Path, tasks: list[str], gold: set, ami: set, mini: set) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task_id", "gold", "ami", "mini"])
        w.writerows([t, t in gold, t in ami, t in mini] for t in tasks)


def main():
    tasks = sorted(json.loads((B / "gold_patch/preds/preds.json").read_text()))
    gold = ids(B / "gold_patch/results/results.json")
    mini = ids(B / "mini-swe-agent_gpt-6.1-sol/results/results.json")
    ami_before = ids(B / "ami-agent/results/results.json", "resolved_ids")
    ami_after = ids(A / "ami-agent/3_final/results.json")
    write(HERE / "patches_before_evaluation.csv", tasks, gold, ami_before, mini)
    write(HERE / "patches_after_evaluation.csv", tasks, gold, ami_after, mini)
    print(f"{len(tasks)} tasks; resolved (gold, ami, mini) before {len(gold)}, {len(ami_before)}, {len(mini)}; "
          f"after {len(gold)}, {len(ami_after)}, {len(mini)}")


if __name__ == "__main__":
    main()
