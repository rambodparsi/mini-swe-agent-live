"""Run folder, run metadata, tables, results.json (SWE-bench-Live format), summary and the run history."""
import csv
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

COLUMNS = ["submission", "instance_id", "outcome", "reason", "resolved", "pred_apply", "test_apply", "timed_out",
           "f2p", "p2p_failed", "f2p_missing", "tests_parsed", "test_seconds", "seconds", "cached", "error"]


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_dir(cfg, config_path: Path) -> Path:
    d = cfg.output_dir / cfg.run_name / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    d.mkdir(parents=True)
    shutil.copy2(config_path, d / "config.yaml")
    return d


def sh(*cmd: str, cwd: Path | None = None) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    return r.stdout.strip() if r.returncode == 0 else ""


def environment(cfg) -> dict:
    here = Path(__file__).parent
    revision = cfg.dataset / "REVISION" if cfg.dataset.is_dir() else None
    return {
        "host": socket.gethostname(),
        "os": platform.platform(),
        "cpus": os.cpu_count(),
        "python": platform.python_version(),
        "docker": sh("docker", "version", "--format", "{{.Server.Version}}"),
        "git_commit": sh("git", "rev-parse", "HEAD", cwd=here),
        "git_dirty": bool(sh("git", "status", "--porcelain", "--", ".", cwd=here.parent)),
        "dataset": str(cfg.dataset),
        "dataset_revision": revision.read_text().strip() if revision and revision.exists() else None,
        "dataset_sha256": hashlib.sha256(cfg.dataset.read_bytes()).hexdigest() if cfg.dataset.is_file() else None,
        "evaluator_reference": "SWE-bench-Live afac77f, RepoLaunch c4b623d",
    }


def write_table(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def results_json(records: list[dict]) -> dict:
    by = lambda *o: [r["instance_id"] for r in records if r["outcome"] in o]
    res = {
        "submitted": len(records),
        "submitted_ids": [r["instance_id"] for r in records],
        "empty_patch": len(by("empty")),
        "empty_patch_ids": by("empty"),
        "success_ids": by("resolved"),
        "failure_ids": by("failed"),
        "error_ids": by("error"),
        "incomplete_ids": [],
    }
    return res | {"success": len(res["success_ids"]), "failure": len(res["failure_ids"]),
                  "error": len(res["error_ids"]), "incomplete": 0}


def reference_ids(path: str) -> set[str]:
    ref = json.loads(Path(path).read_text())
    return set(ref.get("success_ids") or ref.get("resolved_ids") or [])


def write_submission(d: Path, sub, records: list[dict], norm_rows: list[dict]) -> dict:
    d.mkdir(parents=True, exist_ok=True)
    write_table(d / "outcomes.csv", records, COLUMNS)
    (d / "results.json").write_text(json.dumps(results_json(records), indent=1))
    summary = {"tasks": len(records), "resolved": sum(r["resolved"] for r in records),
               "reasons": dict(Counter(r["reason"] for r in records).most_common()),
               "changed_by_normalization": sum(r["changed"] for r in norm_rows)}
    if sub.reference:
        ref, here = reference_ids(sub.reference), {r["instance_id"] for r in records if r["resolved"]}
        tasks = {r["instance_id"] for r in records}
        summary["reference"] = {"path": sub.reference, "resolved_in_reference": len(ref & tasks),
                                "now_resolved": sorted(here - ref), "no_longer_resolved": sorted((ref & tasks) - here)}
    (d / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary


def summary_md(cfg, env: dict, started: str, finished: str, summaries: dict) -> str:
    lines = [f"# {cfg.run_name}", "", f"- Started {started}, finished {finished} (UTC)",
             f"- Host {env['host']}, {env['cpus']} CPUs, Docker {env['docker']}, git {env['git_commit'][:7]}"
             + (" (uncommitted changes)" if env["git_dirty"] else ""),
             f"- Dataset `{env['dataset']}`" + (f" (revision {env['dataset_revision'][:7]})" if env["dataset_revision"] else ""),
             f"- Normalization: repair stripped context {cfg.repair_stripped_context}, drop test files {cfg.drop_test_files}",
             f"- Workers {cfg.workers}, {cfg.cpus} CPUs and {cfg.memory} per container, timeout {cfg.timeout_minutes} min", ""]
    for name, s in summaries.items():
        lines += [f"## {name}", "", f"Resolved **{s['resolved']}/{s['tasks']}**; patches changed by normalization: "
                  f"{s['changed_by_normalization']}.", "", "| Reason | Tasks |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in s["reasons"].items()]
        if "reference" in s:
            r = s["reference"]
            lines += ["", f"Reference `{r['path']}`: {r['resolved_in_reference']} of these tasks resolved there.", "",
                      f"- Now resolved, not in the reference ({len(r['now_resolved'])}): "
                      + (", ".join(r["now_resolved"]) or "none"),
                      f"- Resolved in the reference, not now ({len(r['no_longer_resolved'])}): "
                      + (", ".join(r["no_longer_resolved"]) or "none")]
        lines.append("")
    return "\n".join(lines)


def append_history(cfg, d: Path, entry: dict) -> None:
    with (cfg.output_dir / "runs.jsonl").open("a") as f:
        f.write(json.dumps({"run": str(d.relative_to(cfg.output_dir))} | entry) + "\n")
