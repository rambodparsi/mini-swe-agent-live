"""Final ami-agent results on our server: tasks whose patch normalization changes take the result of the
swe-patch-evaluator runs; all other tasks keep the result of the first server run (same patch, same evaluation).
With several runs, a later run replaces an earlier one for the tasks it contains (e.g. a rerun of timed-out tasks).
Writes after_evaluation/ami-agent/3_final/{results.json, outcomes.csv, summary.json}.

    python main_experiment/data_preparation/build_final_ami_results.py \
        main_experiment/data_preparation/after_evaluation/ami-agent/2_swe_patch_evaluator/ami_problem_tasks/<timestamp> \
        main_experiment/data_preparation/after_evaluation/ami-agent/2_swe_patch_evaluator/ami_conan_timeouts/<timestamp>
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent / "after_evaluation" / "ami-agent"


def read_csv(path: Path) -> list[dict]:
    return list(csv.DictReader(path.open()))


def main(runs: list[Path]):
    first = {r["instance_id"]: r for r in read_csv(HERE / "1_first_server_run" / "outcomes.csv")}
    rerun = {}
    for run in runs:
        rerun |= {r["instance_id"]: r | {"run": run.name} for r in read_csv(run / "ami-agent" / "outcomes.csv")}
    changed = {t for t, r in first.items() if r["normalization"] != "none"}
    missing = changed - set(rerun)
    assert not missing, f"the evaluator run lacks {len(missing)} changed tasks: {sorted(missing)[:5]}"
    controls = sorted(set(rerun) - changed)
    control_diff = [t for t in controls if (rerun[t]["resolved"] == "True") != (first[t]["server_resolved"] == "True")]
    rows = []
    for t in sorted(first):
        f = first[t]
        if t in changed:
            r = rerun[t]
            rows.append({"instance_id": t, "source": f"swe_patch_evaluator {r['run']}", "normalization": f["normalization"],
                         "resolved": r["resolved"] == "True",
                         "reason": "timeout" if r["timed_out"] == "True" and r["resolved"] != "True" else r["reason"],
                         "first_run_resolved": f["server_resolved"] == "True",
                         "leaderboard_resolved": f["leaderboard_resolved"] == "True"})
        else:
            rows.append({"instance_id": t, "source": "first_server_run", "normalization": "none",
                         "resolved": f["server_resolved"] == "True", "reason": f["cause"],
                         "first_run_resolved": f["server_resolved"] == "True",
                         "leaderboard_resolved": f["leaderboard_resolved"] == "True"})
    out = HERE / "3_final"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "outcomes.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    ids = lambda cond: [r["instance_id"] for r in rows if cond(r)]
    results = {"submitted": len(rows), "submitted_ids": [r["instance_id"] for r in rows],
               "empty_patch_ids": ids(lambda r: r["reason"] in ("empty_patch",)),
               "success_ids": ids(lambda r: r["resolved"]), "failure_ids": ids(lambda r: not r["resolved"]),
               "error_ids": ids(lambda r: r["reason"] == "error"), "incomplete_ids": []}
    results |= {"empty_patch": len(results["empty_patch_ids"]), "success": len(results["success_ids"]),
                "failure": len(results["failure_ids"]), "error": len(results["error_ids"]), "incomplete": 0}
    (out / "results.json").write_text(json.dumps(results, indent=1))
    gold = {t for t, f in first.items() if f["gold_passes"] == "True"}
    ch = [r for r in rows if r["instance_id"] in changed]
    summary = {
        "evaluator_runs": [str(r) for r in runs],
        "timeouts": [r["instance_id"] for r in ch if r["reason"] == "timeout"],
        "resolved": len(results["success_ids"]),
        "resolved_where_gold_passes": len(set(results["success_ids"]) & gold),
        "first_server_run_resolved": sum(r["first_run_resolved"] for r in rows),
        "leaderboard_resolved": sum(r["leaderboard_resolved"] for r in rows),
        "changed_tasks": len(changed),
        "changed_resolved_before": sum(r["first_run_resolved"] for r in ch),
        "changed_resolved_now": sum(r["resolved"] for r in ch),
        "changed_reasons_now": dict(Counter(r["reason"] for r in ch).most_common()),
        "controls": len(controls),
        "controls_differing_from_first_run": control_diff,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main([Path(a).resolve() for a in sys.argv[1:]])
