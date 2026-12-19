"""Per-task table of ami-agent's first evaluation on our server: leaderboard vs server result and the cause of every
failure. Writes after_evaluation/ami-agent/1_first_server_run/outcomes.csv.

    python main_experiment/data_preparation/analyse_first_server_run.py \
        main_experiment/data_preparation/before_evaluation/ami_eval_input/eval   # the evaluator's output folder
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "swe-patch-evaluator"))
from swe_patch_evaluator.normalize import normalize  # noqa: E402

OUT = Path(__file__).resolve().parent / "after_evaluation" / "ami-agent" / "1_first_server_run"


def corrupt(patch: str) -> bool:
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-q", d])
        r = subprocess.run(["git", "apply", "--check", "-"], input=patch, text=True, capture_output=True, cwd=d)
    return "corrupt patch" in r.stderr


def main(eval_dir: Path):
    ds = {json.loads(l)["instance_id"]: json.loads(l) for l in (ROOT / "dataset/SWE-bench-Live_lite/lite.jsonl").open()}
    preds = json.loads((ROOT / "agent_runs/ami-agent/preds/preds.json").read_text())
    leaderboard = json.loads((ROOT / "agent_runs/ami-agent/results/results.json").read_text())
    gold = set(json.loads((ROOT / "agent_runs/gold_patch/results/results.json").read_text())["success_ids"])
    server = json.loads((eval_dir / "results.json").read_text())
    lb, srv = set(leaderboard["resolved_ids"]), set(server["success_ids"])
    rows = []
    for tid in sorted(ds):
        patch = preds[tid]["model_patch"] or ""
        norm, info = normalize(patch, True, "overlapping", ds[tid]["test_patch"])
        report_file = eval_dir / tid / "report.json"
        report = json.loads(report_file.read_text()) if report_file.exists() else None
        log_file = eval_dir / tid / "post_patch_log.txt"
        missing_module = bool(log_file.exists() and re.search(r"No module named '[^']+'", log_file.read_text(errors="replace")))
        if not patch.strip():
            cause = "empty_patch"
        elif tid in srv:
            cause = "resolved"
        elif corrupt(patch):
            cause = "patch_corrupt"
        elif info["dropped_test_files"]:
            cause = "test_file_overlap"
        elif report and not report["FAIL_TO_PASS"]["failure"] and report["PASS_TO_PASS"]["failure"]:
            cause = "p2p_fail_only"
        else:
            cause = "tests_fail"
        rows.append({
            "instance_id": tid,
            "gold_passes": tid in gold,
            "leaderboard_resolved": tid in lb,
            "server_resolved": tid in srv,
            "change": "same" if (tid in lb) == (tid in srv) else ("lost" if tid in lb else "gained"),
            "cause": cause,
            "normalization": "+".join(k for k, v in [("repair", info["restored_context_lines"]),
                                                    ("drop_tests", info["dropped_test_files"])] if v) or "none",
            "f2p_passed": f"{len(report['FAIL_TO_PASS']['success'])}/{len(ds[tid]['FAIL_TO_PASS'])}" if report else "",
            "p2p_failed": len(report["PASS_TO_PASS"]["failure"]) if report else "",
            "missing_module_in_log": missing_module,
        })
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "outcomes.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} tasks, server resolved {len(srv)}, leaderboard resolved {len(lb)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
