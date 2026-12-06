"""Task-feature tables T1–T5 for the SWE-bench-Live tasks, joined with how the agents in agent_runs/ did on them.

python -m minilab.scripts.task_tables          # dataset/SWE-bench-Live_lite + agent_runs/ → task_analysis/

T1 task profile · T2 description quality · T3 help in the description · T4 fix scope (gold patch) · T5 extra context.
Scripted columns are filled for every task; LLM-labelled columns (task type, clarity, description quality, solution in
the description, location at file/function/line; see minilab/scripts/label_tasks.py) are read from task_analysis/labels.csv when it has a value, else "pending".
Writes T1_task_profile.csv … T5_extra_context.csv and TASK_TABLES.md (summaries per outcome group).
"""

import json
import re
from pathlib import Path

import pandas as pd
import typer

from minilab.scripts.leaderboard_tables import statuses

app = typer.Typer(add_completion=False)
LOCATION = ["nl_exact", "stack_trace", "keywords", "none"]
LABELS = {  # classes of minilab/scripts/label_tasks.py (sources in minilab/configs/labeling/)
    "task_type": ["bug_fix", "feature_request", "refactoring", "other"],
    "description_quality": ["nl_enough", "repro", "partial_repro", "insufficient"],
    "solution_in_description": ["none", "partial", "complete_nl", "exact_patch", "misleading"],
    "location_file": LOCATION,
    "location_function": LOCATION,
    "location_line": LOCATION,
    "clarity": ["0", "1", "2", "3"],
}
TRACEBACK = re.compile(
    r'Traceback \(most recent call last\)|File \\?"[^"\n]+\\?", line \d+'
)  # also inside logs with escaped quotes
EXPECTED = re.compile(r"\bexpected\b", re.I)
ACTUAL = re.compile(r"\bactual(ly)?\b|\binstead\b|\bbut (it )?(got|get|returns?|gives?)\b", re.I)
LINK = re.compile(r"github\.com/[\w.-]+/[\w.-]+/(pull|commit|compare)/", re.I)
HUNK = re.compile(r"^@@ [^@]+ @@ ?(.*)$")
FILE = re.compile(r"^diff --git a/\S+ b/(\S+)")
DEF = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+(\w+)")


def is_test_path(path: str) -> bool:
    parts = path.lower().split("/")
    return (
        any(p in {"test", "tests", "testing"} for p in parts[:-1])
        or parts[-1].startswith("test_")
        or parts[-1].endswith("_test.py")
    )


def patch_scope(patch: str) -> dict:
    """Files, hunks, added/removed lines and changed functions of a unified diff (functions from hunk headers and
    from def/class lines inside the hunks)."""
    files, functions, hunks, added, removed = [], set(), 0, 0, 0
    for line in patch.splitlines():
        if m := FILE.match(line):  # every changed file has this header, also deleted, renamed and mode-only ones
            files.append(m.group(1))
        elif line.startswith("@@"):
            hunks += 1
            if (m := HUNK.match(line)) and (d := DEF.match(m.group(1))):
                functions.add(f"{files[-1]}:{d.group(1)}")
        elif line.startswith("+") and not line.startswith("+++"):
            added += 1
            if d := DEF.match(line[1:]):
                functions.add(f"{files[-1]}:{d.group(1)}")
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1
    return {"files": files, "functions": functions, "hunks": hunks, "added": added, "removed": removed}


def mentions_file(path: str, text: str) -> bool:
    """The file name (core.py) or its dotted module name (pkg.core, at least two parts) appears in the text."""
    parts = path.removesuffix(".py").split("/")
    module = ".".join(parts[-2:]) if path.endswith(".py") and len(parts) > 1 else None
    return Path(path).name in text or bool(module and re.search(rf"\b{re.escape(module)}\b", text))


def first_prompt(folder: Path, task: str) -> str | None:
    """The first prompt an agent got for a task, from the three trajectory formats in agent_runs/."""
    for path in [
        folder / "trajs" / f"{task}.traj.json",
        folder / "trajs" / f"{task}.json",
        folder / "trajs" / task / "prompt.txt",
    ]:
        if not path.exists():
            continue
        if path.suffix == ".txt":
            return path.read_text()
        t = json.loads(path.read_text())
        if "messages" in t:
            return next(m["content"] for m in t["messages"] if m["role"] == "user")
        return t.get("prompt")
    return None


def summary(df: pd.DataFrame, groups: dict[str, pd.Series], column: str) -> str:
    """One feature by outcome group: % per class (categories, booleans) or median [Q1–Q3] (numbers)."""
    head = "| " + column + " | " + " | ".join(f"{g} (n={int(m.sum())})" for g, m in groups.items()) + " |"
    lines = [head, "|---|" + "---|" * len(groups)]
    s = df[column]
    if s.dtype == bool or column in LABELS or not pd.api.types.is_numeric_dtype(s):
        if (s == "pending").all():
            return f"`{column}`: pending (LLM label, see labels.csv)"
        present = set(s.astype(str))
        order = [c for c in LABELS.get(column, sorted(present)) if c in present] + ["pending"] * (
            "pending" in present and column in LABELS
        )
        for value in order:
            cells = []
            for m in groups.values():
                sub = s[m].astype(str)
                cells.append(f"{100 * (sub == value).mean():.0f}%" if len(sub) else "–")
            lines.append(f"| {value} | " + " | ".join(cells) + " |")
    else:
        cells = []
        for m in groups.values():
            sub = s[m]
            cells.append(f"{sub.median():g} [{sub.quantile(0.25):g}–{sub.quantile(0.75):g}]" if len(sub) else "–")
        lines.append("| median [Q1–Q3] | " + " | ".join(cells) + " |")
    return "\n".join(lines)


@app.command()
def main(
    dataset: Path = typer.Option(Path("dataset/SWE-bench-Live_lite"), "--dataset", help="Saved dataset folder"),
    split: str = typer.Option("lite", "--split"),
    runs: Path = typer.Option(Path("agent_runs"), "--runs", help="Folder with the agents' runs and gold_patch"),
    focus: str = typer.Option("mini-swe-agent_gpt-6.1-sol", "--focus", help="Agent the groups are defined around"),
    out: Path = typer.Option(Path("task_analysis"), "--out", help="Output folder"),
) -> None:
    from datasets import load_dataset

    rows = {r["instance_id"]: r for r in load_dataset(str(dataset), split=split)}
    agents = sorted(
        d.name for d in runs.iterdir() if (d / "results" / "results.json").exists() and d.name != "gold_patch"
    )
    others = [a for a in agents if a != focus]
    status = {a: statuses(runs / a) for a in [*agents, "gold_patch"]}
    out.mkdir(exist_ok=True)
    labels_file = out / "labels.csv"
    if not labels_file.exists():
        pd.DataFrame({"instance_id": sorted(rows), **{c: "" for c in LABELS}}).to_csv(labels_file, index=False)
    labels = (
        pd.read_csv(labels_file, dtype=str)
        .fillna("")
        .set_index("instance_id")
        .reindex(columns=list(LABELS), fill_value="")
    )

    records = []
    for task in sorted(rows):
        r = rows[task]
        issue = r["problem_statement"] or ""
        gold = patch_scope(r["patch"])
        tests = patch_scope(r["test_patch"])
        solved = {a: status[a].get(task) == "resolved" for a in agents}
        names = {f.split(":")[1] for f in gold["functions"]}
        rec = {
            "instance_id": task,
            # T1
            "repo": r["repo"],
            "task_type": labels.at[task, "task_type"] or "pending",
            **{f"solved_{a}": solved[a] for a in agents},
            "solved_by": sum(solved.values()),
            "gold_passes": status["gold_patch"].get(task) == "resolved",
            "group": (
                "solved_by_all"
                if all(solved.values())
                else "solved_by_none"
                if not any(solved.values())
                else "only_focus_missed"
                if all(solved[o] for o in others)
                else "only_focus_solved"
                if solved[focus] and not any(solved[o] for o in others)
                else "mixed"
            ),
            # T2
            "description_quality": labels.at[task, "description_quality"] or "pending",
            "clarity": labels.at[task, "clarity"] or "pending",
            "issue_words": len(issue.split()),
            # T3
            **{f"location_{g}": labels.at[task, f"location_{g}"] or "pending" for g in ["file", "function", "line"]},
            "mentions_gold_file": any(mentions_file(f, issue) for f in gold["files"]),
            "mentions_gold_function": any(re.search(rf"\b{re.escape(n)}\b", issue) for n in names),
            "solution_in_description": labels.at[task, "solution_in_description"] or "pending",
            "has_code_block": "```" in issue,
            "has_traceback": bool(TRACEBACK.search(issue)),
            "has_expected_actual": bool(EXPECTED.search(issue) and ACTUAL.search(issue)),
            "has_pr_or_commit_link": bool(LINK.search(issue)),
            # T4
            "gold_files": len(gold["files"]),
            "gold_py_files": sum(f.endswith(".py") for f in gold["files"]),
            "gold_non_test_files_tested": sum(is_test_path(f) for f in gold["files"]),
            "gold_hunks": gold["hunks"],
            "gold_lines_added": gold["added"],
            "gold_lines_removed": gold["removed"],
            "gold_functions": len(gold["functions"]),
            "multi_file": len(gold["files"]) > 1,
            "test_patch_files": len(tests["files"]),
            "fail_to_pass": len(r["FAIL_TO_PASS"]),
            "pass_to_pass": len(r["PASS_TO_PASS"]),
            # T5
            "hints_words": len((r["hints_text"] or "").split()),
        }
        hint = (r["hints_text"] or "").strip()[:80]
        for a in agents:
            prompt = first_prompt(runs / a, task)
            rec[f"prompt_words_{a}"] = len(prompt.split()) if prompt else None
            rec[f"got_hints_{a}"] = bool(prompt and hint and hint in prompt)
            rec[f"got_test_names_{a}"] = bool(
                prompt and any(t.split("::")[-1][:60] in prompt for t in r["FAIL_TO_PASS"])
            )
        records.append(rec)
    df = pd.DataFrame(records)
    df["issue_words_quartile"] = pd.qcut(df["issue_words"], 4, labels=["Q1 short", "Q2", "Q3", "Q4 long"]).astype(str)
    df = df.drop(columns="gold_non_test_files_tested")

    tables = {
        "T1_task_profile": ["repo", "task_type", *[f"solved_{a}" for a in agents], "solved_by", "gold_passes", "group"],
        "T2_description_quality": ["description_quality", "clarity", "issue_words", "issue_words_quartile"],
        "T3_help_in_description": ["location_file", "location_function", "location_line", "mentions_gold_file", "mentions_gold_function", "solution_in_description",
                                   "has_code_block", "has_traceback", "has_expected_actual", "has_pr_or_commit_link"],
        "T4_fix_scope": ["gold_files", "gold_py_files", "gold_hunks", "gold_lines_added", "gold_lines_removed",
                         "gold_functions", "multi_file", "test_patch_files", "fail_to_pass", "pass_to_pass"],
        "T5_extra_context": ["hints_words", *[f"{k}_{a}" for a in agents for k in ["prompt_words", "got_hints", "got_test_names"]]],
    }  # fmt: skip
    for name, cols in tables.items():
        df[["instance_id", *cols]].to_csv(out / f"{name}.csv", index=False)

    solvable = df["gold_passes"]
    groups = {
        "all": pd.Series(True, index=df.index),
        "solved by all": df["group"] == "solved_by_all",
        "solved by none (gold passes)": (df["group"] == "solved_by_none") & solvable,
        f"only {focus} missed": df["group"] == "only_focus_missed",
        f"only {focus} solved": df["group"] == "only_focus_solved",
        "gold fails here": ~solvable,
    }
    titles = {
        "T1_task_profile": "What is this task, and how did agents do on it?",
        "T2_description_quality": "Can the problem be understood from the issue?",
        "T3_help_in_description": "Does the issue give away where or how to fix it?",
        "T4_fix_scope": "How big is the real fix (gold patch)?",
        "T5_extra_context": "What did each agent get besides the issue?",
    }
    doc = [
        "# Task features of SWE-bench-Live lite, by outcome group",
        "",
        f"{len(df)} tasks; agents: {', '.join(agents)}; groups are defined around `{focus}`. Per-task data: the CSV files "
        "next to this page. Rebuild with `python -m minilab.scripts.task_tables`. LLM-labelled features stay *pending* "
        "until `labels.csv` is filled.",
        "",
        "Categories and yes/no features: % of the group's tasks. Numbers: median [Q1–Q3]. A group is the set of tasks in",
        'the column header; "solved by none" counts only tasks whose gold patch passes on our server.',
        "",
    ]
    for name, cols in tables.items():
        doc += [
            f"## {name.replace('_', ' ', 1).replace('_', ' ')}",
            "",
            f"*{titles[name]}* Data: [`{name}.csv`]({name}.csv)",
            "",
        ]
        for col in cols:
            if col == "repo" or col.startswith("solved_") and col != "solved_by" or col == "group":
                continue
            doc += [summary(df, groups, col), ""]
    top = df["repo"].value_counts().head(10)
    doc += [
        "## Repositories with the most tasks",
        "",
        "| repo | tasks | solved by all | solved by none | only focus missed |",
        "|---|---|---|---|---|",
    ]
    doc += [
        f"| {repo} | {n} | {int((df[df.repo == repo].group == 'solved_by_all').sum())} | {int((df[df.repo == repo].group == 'solved_by_none').sum())}"
        f" | {int((df[df.repo == repo].group == 'only_focus_missed').sum())} |"
        for repo, n in top.items()
    ]
    (out / "TASK_TABLES.md").write_text("\n".join(doc) + "\n")
    print(f"{len(df)} tasks → {out}/T1…T5 CSV files and TASK_TABLES.md (labels: {labels_file})")


if __name__ == "__main__":
    app()
