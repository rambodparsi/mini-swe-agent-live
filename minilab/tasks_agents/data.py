"""Load everything the three-level analysis needs into two tables.

tasks: one row per SWE-bench-Live lite task (dataset fields, scripted features of task_analysis/T1–T5, the GPT-5.1
labels, gold-patch outcome on our server, and derived model inputs). runs: one row per agent × task (outcome, patch
measures against the gold patch, steps, cost and how the run ended, read from agent_runs/<agent>/).
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from minilab.scripts.task_tables import is_test_path


@dataclass(frozen=True)
class Agent:
    folder: str
    label: str
    model: str
    color: str
    source: str


AGENTS = {
    "mini": Agent("mini-swe-agent_gpt-6.1-sol", "mini-SWE-agent", "GPT-6.1-sol", "#2563EB", "our run, evaluated on our server"),
    "ami": Agent("ami-agent", "ami-agent", "Claude Opus 4.6", "#D97706", "leaderboard submission"),
    "tianxi": Agent("tianxicode_deepseek-flash", "TianxiCode", "DeepSeek-Flash", "#7C3AED", "leaderboard submission"),
}  # fmt: skip
K = list(AGENTS)
LEADERBOARD = Path("patch_diff/mini-swe-agent_vs_leaderboards_preds_and_trajs/resolved_by_instance.csv")
FILE = re.compile(r"^diff --git a/(\S+) b/", re.M)


@dataclass
class Data:
    tasks: pd.DataFrame
    runs: pd.DataFrame
    leaderboard: pd.DataFrame

    @property
    def gold(self) -> pd.DataFrame:
        """Tasks whose gold patch passes on our server."""
        return self.tasks[self.tasks.gold_passes]

    @property
    def joined(self) -> pd.DataFrame:
        """Runs on gold-passing tasks, with every task column (Level 3)."""
        return self.runs[self.runs.gold_passes].drop(columns=["gold_passes", "repo"]).merge(self.gold, on="instance_id")


def changed_lines(patch: str, source_only: bool = True) -> set[tuple[str, str]]:
    """(+/-, stripped line) pairs of a unified diff, test files left out when source_only."""
    out, current = set(), None
    for line in (patch or "").splitlines():
        if m := FILE.match(line):
            current = m.group(1)
        elif current and not (source_only and is_test_path(current)) and line[:1] in "+-":
            if not line.startswith(("+++", "---")):
                out.add((line[0], line[1:].strip()))
    return out


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else np.nan


def python_sources(files) -> set[str]:
    return {f for f in files if f.endswith(".py") and not is_test_path(f)}


def load_tasks(root: Path) -> pd.DataFrame:
    t = pd.read_csv(root / "task_analysis/T1_task_profile.csv")[["instance_id", "repo", "task_type"]]
    for name in ["T2_description_quality", "T3_help_in_description", "T4_fix_scope", "T5_extra_context"]:
        t = t.merge(pd.read_csv(root / f"task_analysis/{name}.csv"), on="instance_id")
    ds = pd.read_csv(root / "dataset/SWE-bench-Live_lite/lite.csv")
    ds["created"] = pd.to_datetime(ds.created_at.str.strip('"'))
    ds["issue"] = ds.issue_numbers.map(lambda s: (json.loads(s) or [""])[0])
    t = t.merge(ds[["instance_id", "created", "patch", "pull_number", "issue"]], on="instance_id")
    gold = json.loads((root / "agent_runs/gold_patch/results/results.json").read_text())
    t["gold_passes"] = t.instance_id.isin(gold["success_ids"])
    t["link"] = "https://github.com/" + t.repo + "/pull/" + t.pull_number.astype(str)
    t["gold_lines"] = t.gold_lines_added + t.gold_lines_removed
    t["gold_py"] = t.patch.map(lambda p: python_sources(FILE.findall(p)))
    t["type3"] = t.task_type.map({"bug_fix": "bug fix", "feature_request": "feature request"}).fillna("refactor/other")
    t["spec"] = np.where(t.clarity == 0, "well specified", "under-specified")
    t["size"] = np.where(t.gold_lines <= t.gold_lines.median(), "small fix", "large fix")
    t["typology"] = t.spec + " / " + t["size"]
    t["days"] = (t.created - t.created.min()).dt.days
    t["month"] = t.created.dt.to_period("M").astype(str)
    t["log2_lines"] = np.log2(t.gold_lines.clip(lower=1))
    t["multi_file"] = (t.gold_files >= 2).astype(int)
    t["log2_f2p"] = np.log2(t.fail_to_pass.clip(lower=1))
    t["unclear"] = (t.clarity >= 1).astype(int)
    t["loc_named"] = t.location_file.isin(["nl_exact", "stack_trace"]).astype(int)
    t["sol_full"] = t.solution_in_description.isin(["complete_nl", "exact_patch"]).astype(int)
    t["feature"] = (t.task_type == "feature_request").astype(int)
    return t


def trajectory(agent: str, folder: Path, task: str) -> dict:
    """Steps (the agent's own count), cost (USD, self-reported), wall time (s) and how the run ended."""
    if agent == "mini":
        info = json.loads((folder / f"{task}.traj.json").read_text())["info"]
        stats = info["model_stats"]
        return dict(steps=stats["api_calls"], cost=stats["instance_cost"], wall=float(info["wall_time_seconds"]),
                    exit=info["exit_status"])  # fmt: skip
    if agent == "ami":
        if not (path := folder / f"{task}.json").exists():
            return dict(steps=np.nan, cost=np.nan, wall=np.nan, exit="no trajectory")
        tj = json.loads(path.read_text())
        return dict(steps=tj["turns"], cost=tj["usage"]["estimatedCost"], wall=tj["elapsedMs"] / 1000,
                    exit=tj["exitReason"])  # fmt: skip
    meta = json.loads((folder / task / "meta.json").read_text())
    return dict(steps=meta["steps"], cost=meta["cost"], wall=meta["duration_s"],
                exit="timed out" if meta["timed_out"] else meta["status"])  # fmt: skip


def outcome(resolved: bool, empty: bool, error: bool) -> str:
    return "resolved" if resolved else "empty patch" if empty else "evaluation error" if error else "patch fails tests"


def load_runs(root: Path, tasks: pd.DataFrame) -> pd.DataFrame:
    rows, gold = [], tasks.set_index("instance_id")
    for key, agent in AGENTS.items():
        base = root / "agent_runs" / agent.folder
        preds = json.loads((base / "preds/preds.json").read_text())
        res = json.loads((base / "results/results.json").read_text())
        resolved = set(res.get("success_ids") or res["resolved_ids"])
        errors = set(res.get("error_ids", [])) | set(res.get("incomplete_ids", []))
        for task in tasks.instance_id:
            patch = (preds.get(task) or {}).get("model_patch") or ""
            files = FILE.findall(patch)
            lines = [ln for ln in patch.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
            py, gold_py = python_sources(files), gold.at[task, "gold_py"]
            empty = task in set(res.get("empty_patch_ids", [])) or not patch.strip()
            sim = jaccard(changed_lines(patch), changed_lines(gold.at[task, "patch"]))
            rows.append(dict(agent=key, instance_id=task, resolved=task in resolved, empty=empty, error_listed=task in errors,
                             outcome=outcome(task in resolved, empty, task in errors), p_files=len(files),
                             p_lines=len(lines), edits_tests=any(map(is_test_path, files)),
                             recall=len(py & gold_py) / len(gold_py) if gold_py else np.nan,
                             precision=len(py & gold_py) / len(py) if py else np.nan, gold_sim=sim,
                             **trajectory(key, base / "trajs", task)))  # fmt: skip
    runs = pd.DataFrame(rows).merge(tasks[["instance_id", "repo", "gold_passes", "gold_lines"]], on="instance_id")
    runs["identical"] = runs.gold_sim == 1
    runs["size_ratio"] = runs.p_lines.clip(lower=1) / runs.gold_lines.clip(lower=1)
    return runs.drop(columns="gold_lines")


def load(root: Path) -> Data:
    tasks = load_tasks(root)
    board = pd.read_csv(root / LEADERBOARD).drop(columns="resolved_by")
    return Data(tasks, load_runs(root, tasks), board)


def wilson(k: int, n: int) -> tuple[float, float]:
    """95% Wilson score interval of k successes in n trials (Wilson 1927)."""
    return proportion_confint(k, n, method="wilson")
