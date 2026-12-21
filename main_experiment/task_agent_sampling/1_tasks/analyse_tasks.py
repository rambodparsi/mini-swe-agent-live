"""Part 1 of task_agent_sampling: the 300 SWE-bench-Live lite tasks on their own (no agent results).

Scripted features only (no LLM labels): repository, month, issue text, gold fix, tests, gold result on our server.
The analysis set is the 274 tasks whose gold patch passes on our server; nothing else is excluded. The agents'
results (mini-SWE-agent, ami-agent final) appear only in the overview table and figure F1.

    python main_experiment/task_agent_sampling/1_tasks/analyse_tasks.py      # from the repository root

Needs pandas, matplotlib and scipy. Writes tables/ and figures/ next to this file.
"""
import json
import re
import sys
from pathlib import Path, PurePosixPath

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "swe-patch-evaluator"))
from swe_patch_evaluator.normalize import is_test_file, split_files  # noqa: E402

DATASET = ROOT / "dataset/SWE-bench-Live_lite/lite.jsonl"
PREP = ROOT / "main_experiment/data_preparation"
TABLES, FIGURES = HERE / "tables", HERE / "figures"
POOL, DROPPED = "#2b6cb0", "#c05621"  # analysis set (gold passes), gold fails
HUNK = re.compile(r"^@@ [^@]* @@ ?(.*)$", re.M)
DEF = re.compile(r"^[+-]\s*(?:async\s+)?(?:def|class)\s+(\w+)", re.M)
CONTEXT_NAME = re.compile(r"(?:def|class)\s+(\w+)")


def file_kind(path: str) -> str:
    p = PurePosixPath(path.lower())
    if is_test_file(path):
        return "test"
    if p.suffix in {".md", ".rst"} or "docs" in p.parts or "doc" in p.parts or p.name.startswith(("changelog", "news")):
        return "doc"
    return "source" if p.suffix == ".py" else "other"


def changed_lines(diff: str) -> tuple[int, int]:
    lines = [l for l in diff.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    return sum(l.startswith("+") for l in lines), sum(l.startswith("-") for l in lines)


def patch_features(patch: str) -> dict:
    files = [(b, file_kind(b), d) for a, b, d in split_files(patch)]
    src = [d for _, k, d in files if k == "source"]
    src_text = "".join(src)
    add, rem = changed_lines(src_text)
    funcs = {m for h in HUNK.findall(src_text) for m in CONTEXT_NAME.findall(h)} | set(DEF.findall(src_text))
    return {
        "gold_files": len(files),
        "gold_source_files": len(src),
        "gold_test_files": sum(k == "test" for _, k, _ in files),
        "gold_doc_files": sum(k == "doc" for _, k, _ in files),
        "gold_other_files": sum(k == "other" for _, k, _ in files),
        "gold_new_files": patch.count("\nnew file mode"),
        "gold_hunks": len(HUNK.findall(src_text)),
        "gold_lines_added": add,
        "gold_lines_removed": rem,
        "gold_lines_changed": add + rem,
        "gold_functions": len(funcs),
        "_paths": [b for b, k, _ in files if k == "source"],
        "_funcs": funcs,
    }


def issue_features(text: str, paths: list[str], funcs: set[str]) -> dict:
    words = len(text.split())
    names = {PurePosixPath(p).name for p in paths} | {p for p in paths} | {
        p.removesuffix(".py").replace("/", ".") for p in paths}
    return {
        "issue_words": words,
        "issue_code_blocks": text.count("```") // 2,
        "issue_has_code": "```" in text or bool(re.search(r"^( {4}|\t)\S", text, re.M)),
        "issue_has_traceback": "Traceback (most recent call last)" in text,
        "issue_has_link": bool(re.search(r"https?://", text)),
        "issue_names_gold_file": any(n and n in text for n in names),
        "issue_names_gold_function": any(re.search(rf"\b{re.escape(f)}\b", text) for f in funcs if len(f) >= 4),
    }


def build() -> pd.DataFrame:
    ds = [json.loads(l) for l in DATASET.read_text().splitlines() if l.strip()]
    results = pd.read_csv(PREP / "patches_after_evaluation.csv").set_index("task_id")
    rows = []
    for d in ds:
        g = patch_features(d["patch"])
        tp_add, _ = changed_lines(d["test_patch"])
        row = {
            "instance_id": d["instance_id"],
            "repo": d["repo"],
            "month": d["created_at"][:7],
            **issue_features(d["problem_statement"], g.pop("_paths"), g.pop("_funcs")),
            "has_hints": bool(d["hints_text"].strip()),
            "hints_words": len(d["hints_text"].split()),
            **g,
            "f2p_tests": len(d["FAIL_TO_PASS"]),
            "p2p_tests": len(d["PASS_TO_PASS"]),
            "test_patch_files": len(split_files(d["test_patch"])),
            "test_patch_lines_added": tp_add,
            "has_rebuild_cmds": bool(d.get("rebuild_cmds")),
            "gold_passes": bool(results.at[d["instance_id"], "gold"]),
            "mini_resolved": bool(results.at[d["instance_id"], "mini"]),
            "ami_resolved": bool(results.at[d["instance_id"], "ami"]),
        }
        row["in_pool"] = row["gold_passes"]
        rows.append(row)
    return pd.DataFrame(rows).sort_values("instance_id").reset_index(drop=True)


NUMERIC = ["issue_words", "issue_code_blocks", "hints_words", "gold_files", "gold_source_files", "gold_hunks",
           "gold_lines_changed", "gold_lines_added", "gold_lines_removed", "gold_functions", "gold_new_files",
           "f2p_tests", "p2p_tests", "test_patch_files", "test_patch_lines_added"]
BINARY = ["issue_has_code", "issue_has_traceback", "issue_has_link", "issue_names_gold_file",
          "issue_names_gold_function", "has_hints", "has_rebuild_cmds"]


def summary(df: pd.DataFrame) -> pd.DataFrame:
    groups = {"all_300": df, "gold_passes": df[df.in_pool], "gold_fails": df[~df.in_pool]}
    rows = []
    for col in NUMERIC:
        r = {"feature": col, "type": "numeric"}
        for name, g in groups.items():
            q = g[col].quantile([0.25, 0.5, 0.75])
            r[f"{name}_median"], r[f"{name}_iqr"] = q[0.5], f"{q[0.25]:g}-{q[0.75]:g}"
            r[f"{name}_mean"], r[f"{name}_max"] = round(g[col].mean(), 2), g[col].max()
        r["p_gold_passes_vs_fails"] = stats.mannwhitneyu(groups["gold_passes"][col], groups["gold_fails"][col]).pvalue
        rows.append(r)
    for col in BINARY:
        r = {"feature": col, "type": "share"}
        for name, g in groups.items():
            r[f"{name}_median"] = round(g[col].mean(), 3)
        t = pd.crosstab(df.in_pool, df[col]).reindex(index=[True, False], columns=[True, False], fill_value=0)
        r["p_gold_passes_vs_fails"] = stats.fisher_exact(t.values).pvalue
        rows.append(r)
    out = pd.DataFrame(rows).rename(columns={f"{n}_median": f"{n}_median_or_share" for n in groups})
    out["p_gold_passes_vs_fails"] = out["p_gold_passes_vs_fails"].round(4)
    return out


def tables(df: pd.DataFrame) -> None:
    TABLES.mkdir(exist_ok=True)
    df.to_csv(TABLES / "tasks.csv", index=False)
    pool = df[df.in_pool]
    overview = pd.DataFrame([
        {"set": "SWE-bench-Live lite tasks", "tasks": len(df), "of_300": 1.0, "of_274": None},
        {"set": "gold patch passes on our server", "tasks": len(pool), "of_300": len(pool) / len(df), "of_274": 1.0},
        {"set": "mini-SWE-agent resolves", "tasks": int(pool.mini_resolved.sum()),
         "of_300": None, "of_274": pool.mini_resolved.mean()},
        {"set": "ami-agent resolves (final)", "tasks": int(pool.ami_resolved.sum()),
         "of_300": None, "of_274": pool.ami_resolved.mean()},
    ]).round(3)
    overview.to_csv(TABLES / "T1_overview.csv", index=False)
    by_repo = df.groupby("repo").agg(tasks=("instance_id", "size"), gold_passes=("gold_passes", "sum"),
                                     median_gold_lines=("gold_lines_changed", "median"),
                                     median_f2p=("f2p_tests", "median")).sort_values("tasks", ascending=False)
    by_repo["share_of_274"] = (by_repo.gold_passes / by_repo.gold_passes.sum()).round(3)
    by_repo.to_csv(TABLES / "T2_repositories.csv")
    by_month = df.groupby("month").agg(tasks=("instance_id", "size"), gold_passes=("gold_passes", "sum"),
                                       repos=("repo", "nunique"))
    by_month.to_csv(TABLES / "T3_months.csv")
    summary(df).to_csv(TABLES / "T4_features_gold_passes_vs_fails.csv", index=False)
    size = pd.cut(pool.gold_lines_changed, [-1, 0, 5, 15, 50, 150, np.inf],
                  labels=["0 (no .py change)", "1-5", "6-15", "16-50", "51-150", ">150"])
    files = pool.gold_source_files.clip(upper=4).map({0: "0", 1: "1", 2: "2", 3: "3", 4: "4+"})
    pd.crosstab(size, files, margins=True).rename_axis(index="gold lines changed", columns="gold source files") \
        .to_csv(TABLES / "T5_fix_size_bands.csv")
    cols = ["issue_words", "gold_lines_changed", "gold_source_files", "gold_hunks", "gold_functions", "f2p_tests",
            "p2p_tests", "hints_words"]
    pool[cols].corr(method="spearman").round(2).to_csv(TABLES / "T6_spearman.csv")
    df[~df.in_pool][["instance_id", "repo", "gold_lines_changed", "f2p_tests"]].to_csv(
        TABLES / "T7_gold_fails.csv", index=False)


def figures(df: pd.DataFrame) -> None:
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    pool, excl = df[df.in_pool], df[~df.in_pool]

    ov = pd.read_csv(TABLES / "T1_overview.csv")
    fig, ax = plt.subplots(figsize=(6, 2.4))
    ax.barh(ov.set[::-1], ov.tasks[::-1], color=["#d69e2e", "#805ad5", POOL, "#a0aec0"])
    for y, (v, share) in enumerate(zip(ov.tasks[::-1], ov.of_274[::-1])):
        ax.text(v + 3, y, f"{v}" + (f"  ({share:.0%} of 274)" if share == share and share < 1 else ""), va="center")
    ax.set_xlim(0, 360)
    ax.set_xlabel("tasks")
    ax.set_title("F1. Tasks, gold patch and agents (agents on the 274 gold-passing tasks)", loc="left")
    fig.savefig(FIGURES / "F1_overview.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    counts = df.groupby("repo").in_pool.agg(pool="sum", total="size").sort_values("total")
    counts["excluded"] = counts.total - counts.pool
    top, rest = counts.tail(20), counts.iloc[:-20]
    fig, ax = plt.subplots(figsize=(6.5, 6))
    ax.barh(top.index, top.pool, color=POOL, label="gold passes")
    ax.barh(top.index, top.excluded, left=top.pool, color=DROPPED, label="gold fails")
    ax.set_xlabel("tasks")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title(f"F2. Tasks per repository: the 20 largest of {len(counts)}\n(the other {len(rest)} repositories have "
                 f"{int(rest.total.sum())} tasks, at most {int(rest.total.max())} each)", loc="left")
    fig.savefig(FIGURES / "F2_repositories.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    m = df.groupby("month").in_pool.agg(pool="sum", total="size")
    fig, ax = plt.subplots(figsize=(6, 2.6))
    ax.bar(m.index, m.pool, color=POOL, label="gold passes")
    ax.bar(m.index, m.total - m.pool, bottom=m.pool, color=DROPPED, label="gold fails")
    ax.set_ylabel("tasks")
    ax.legend(frameon=False, ncol=2, loc="upper left", bbox_to_anchor=(0, 1.18))
    ax.set_title("F3. Tasks per month (issue creation)", loc="left", pad=22)
    fig.savefig(FIGURES / "F3_months.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    panels = [("issue_words", "issue length (words)"), ("gold_lines_changed", "gold fix: changed source lines"),
              ("gold_source_files", "gold fix: source files"), ("f2p_tests", "FAIL_TO_PASS tests")]
    fig, axes = plt.subplots(2, 2, figsize=(7, 5))
    for ax, (col, label) in zip(axes.flat, panels):
        lo, hi = max(df[col].min(), 1), df[col].max()
        bins = np.unique(np.geomspace(lo, hi + 1, 18).round()) if hi > 20 else np.arange(lo - 0.5, hi + 1.5)
        ax.hist([pool[col].clip(lower=lo), excl[col].clip(lower=lo)], bins=bins, stacked=True,
                color=[POOL, DROPPED], label=["gold passes", "gold fails"])
        if hi > 20:
            ax.set_xscale("log")
        ax.axvline(pool[col].median(), color="black", lw=0.8, ls="--")
        ax.set_title(f"{label}\nmedian (274 tasks) {pool[col].median():g}", loc="left", fontsize=9)
        ax.set_ylabel("tasks")
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle("F4. Distributions of the main task features", x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(FIGURES / "F4_distributions.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    labels = {"issue_has_code": "code in issue", "issue_has_traceback": "traceback", "issue_has_link": "link",
              "issue_names_gold_file": "names a gold file", "issue_names_gold_function": "names a gold function",
              "has_hints": "has hints (hints_text)"}
    share = pd.DataFrame({"gold passes": pool[list(labels)].mean(), "gold fails": excl[list(labels)].mean()})
    share.index = [labels[i] for i in share.index]
    fig, ax = plt.subplots(figsize=(6, 3.2))
    y = np.arange(len(share))
    ax.barh(y + 0.2, share["gold passes"], 0.4, color=POOL, label=f"gold passes (n={len(pool)})")
    ax.barh(y - 0.2, share["gold fails"], 0.4, color=DROPPED, label=f"gold fails (n={len(excl)})")
    ax.set_yticks(y, share.index)
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of tasks")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
    ax.set_title("F5. What the issue text contains", loc="left")
    fig.savefig(FIGURES / "F5_issue_contents.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.5, 4))
    for g, c, lab in [(pool, POOL, "candidate pool"), (excl, DROPPED, "excluded")]:
        ax.scatter(g.issue_words.clip(lower=1), g.gold_lines_changed.clip(lower=1), s=12, alpha=0.6, color=c, label=lab)
    rho = stats.spearmanr(pool.issue_words, pool.gold_lines_changed).statistic
    ax.set(xscale="log", yscale="log", xlabel="issue length (words)", ylabel="gold fix: changed source lines")
    ax.legend(frameon=False)
    ax.set_title(f"F6. Issue length vs fix size (Spearman ρ = {rho:.2f}, 274 tasks)", loc="left")
    fig.savefig(FIGURES / "F6_issue_vs_fix_size.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    corr = pd.read_csv(TABLES / "T6_spearman.csv", index_col=0)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=45, ha="right")
    ax.set_yticks(range(len(corr)), corr.index)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if abs(corr.values[i, j]) > 0.6 else "black")
    fig.colorbar(im, ax=ax, shrink=0.8, label="Spearman ρ")
    ax.set_title("F7. Feature correlations (274 gold-passing tasks)", loc="left")
    fig.savefig(FIGURES / "F7_correlations.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    df = build()
    tables(df)
    figures(df)
    pool = df[df.in_pool]
    print(f"{len(df)} tasks, {len(pool)} gold passes (analysis set); mini {int(pool.mini_resolved.sum())}, "
          f"ami {int(pool.ami_resolved.sum())}; {pool.repo.nunique()} repositories; "
          f"median gold lines {pool.gold_lines_changed.median():g}, F2P {pool.f2p_tests.median():g}")
    print(f"tables: {TABLES}\nfigures: {FIGURES}")


if __name__ == "__main__":
    main()
