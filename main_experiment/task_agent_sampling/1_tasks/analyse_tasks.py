"""Part 1 of task_agent_sampling: the 300 SWE-bench-Live lite tasks on their own (no agent results).

Scripted features only (no LLM labels): repository, month, issue text, gold fix, tests, gold result on our server.
The only agent information used is the filter of the candidate pool: tasks whose ami-agent patch is empty.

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
POOL, DROPPED = "#2b6cb0", "#c05621"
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
    gold = set(json.loads((PREP / "before_evaluation/gold_patch/results/results.json").read_text())["success_ids"])
    final = pd.read_csv(PREP / "after_evaluation/ami-agent/3_final/outcomes.csv")
    ami_empty = set(final.loc[final.reason == "empty_patch", "instance_id"])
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
            "gold_passes": d["instance_id"] in gold,
            "ami_patch_empty": d["instance_id"] in ami_empty,
        }
        row["in_pool"] = row["gold_passes"] and not row["ami_patch_empty"]
        row["excluded_because"] = ("gold_fails" if not row["gold_passes"] else
                                   "ami_patch_empty" if row["ami_patch_empty"] else "")
        rows.append(row)
    return pd.DataFrame(rows).sort_values("instance_id").reset_index(drop=True)


NUMERIC = ["issue_words", "issue_code_blocks", "hints_words", "gold_files", "gold_source_files", "gold_hunks",
           "gold_lines_changed", "gold_lines_added", "gold_lines_removed", "gold_functions", "gold_new_files",
           "f2p_tests", "p2p_tests", "test_patch_files", "test_patch_lines_added"]
BINARY = ["issue_has_code", "issue_has_traceback", "issue_has_link", "issue_names_gold_file",
          "issue_names_gold_function", "has_hints", "has_rebuild_cmds"]


def summary(df: pd.DataFrame) -> pd.DataFrame:
    groups = {"all_300": df, "pool": df[df.in_pool], "excluded": df[~df.in_pool]}
    rows = []
    for col in NUMERIC:
        r = {"feature": col, "type": "numeric"}
        for name, g in groups.items():
            q = g[col].quantile([0.25, 0.5, 0.75])
            r[f"{name}_median"], r[f"{name}_iqr"] = q[0.5], f"{q[0.25]:g}-{q[0.75]:g}"
            r[f"{name}_mean"], r[f"{name}_max"] = round(g[col].mean(), 2), g[col].max()
        r["p_pool_vs_excluded"] = stats.mannwhitneyu(groups["pool"][col], groups["excluded"][col]).pvalue
        rows.append(r)
    for col in BINARY:
        r = {"feature": col, "type": "share"}
        for name, g in groups.items():
            r[f"{name}_median"] = round(g[col].mean(), 3)
        t = pd.crosstab(df.in_pool, df[col]).reindex(index=[True, False], columns=[True, False], fill_value=0)
        r["p_pool_vs_excluded"] = stats.fisher_exact(t.values).pvalue
        rows.append(r)
    out = pd.DataFrame(rows).rename(columns={f"{n}_median": f"{n}_median_or_share" for n in groups})
    out["p_pool_vs_excluded"] = out["p_pool_vs_excluded"].round(4)
    return out


def tables(df: pd.DataFrame) -> None:
    TABLES.mkdir(exist_ok=True)
    df.to_csv(TABLES / "tasks.csv", index=False)
    pool = df[df.in_pool]
    funnel = pd.DataFrame([
        {"step": "SWE-bench-Live lite tasks", "tasks": len(df), "removed": 0},
        {"step": "gold patch passes on our server", "tasks": int(df.gold_passes.sum()),
         "removed": int((~df.gold_passes).sum())},
        {"step": "ami-agent patch not empty (candidate pool)", "tasks": len(pool),
         "removed": int((df.gold_passes & df.ami_patch_empty).sum())},
    ])
    funnel.to_csv(TABLES / "T1_funnel.csv", index=False)
    by_repo = df.groupby("repo").agg(tasks=("instance_id", "size"), gold_passes=("gold_passes", "sum"),
                                     pool=("in_pool", "sum"),
                                     median_gold_lines=("gold_lines_changed", "median"),
                                     median_f2p=("f2p_tests", "median")).sort_values("tasks", ascending=False)
    by_repo["share_of_pool"] = (by_repo.pool / by_repo.pool.sum()).round(3)
    by_repo.to_csv(TABLES / "T2_repositories.csv")
    by_month = df.groupby("month").agg(tasks=("instance_id", "size"), gold_passes=("gold_passes", "sum"),
                                       pool=("in_pool", "sum"), repos=("repo", "nunique"))
    by_month.to_csv(TABLES / "T3_months.csv")
    summary(df).to_csv(TABLES / "T4_features_pool_vs_excluded.csv", index=False)
    size = pd.cut(pool.gold_lines_changed, [-1, 0, 5, 15, 50, 150, np.inf],
                  labels=["0 (no .py change)", "1-5", "6-15", "16-50", "51-150", ">150"])
    files = pool.gold_source_files.clip(upper=4).map({0: "0", 1: "1", 2: "2", 3: "3", 4: "4+"})
    pd.crosstab(size, files, margins=True).rename_axis(index="gold lines changed", columns="gold source files") \
        .to_csv(TABLES / "T5_pool_fix_size_bands.csv")
    cols = ["issue_words", "gold_lines_changed", "gold_source_files", "gold_hunks", "gold_functions", "f2p_tests",
            "p2p_tests", "hints_words"]
    pool[cols].corr(method="spearman").round(2).to_csv(TABLES / "T6_pool_spearman.csv")
    excl = df[~df.in_pool][["instance_id", "repo", "excluded_because", "gold_lines_changed", "f2p_tests"]]
    excl.to_csv(TABLES / "T7_excluded_tasks.csv", index=False)


def figures(df: pd.DataFrame) -> None:
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    pool, excl = df[df.in_pool], df[~df.in_pool]

    fig, ax = plt.subplots(figsize=(6, 2.2))
    steps = pd.read_csv(TABLES / "T1_funnel.csv")
    ax.barh(steps.step[::-1], steps.tasks[::-1], color=["#2b6cb0", "#4a90d9", "#a0aec0"])
    for y, v in enumerate(steps.tasks[::-1]):
        ax.text(v + 3, y, str(v), va="center")
    ax.set_xlim(0, 330)
    ax.set_xlabel("tasks")
    ax.set_title("F1. From 300 tasks to the candidate pool", loc="left")
    fig.savefig(FIGURES / "F1_funnel.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    counts = df.groupby("repo").in_pool.agg(pool="sum", total="size").sort_values("total")
    counts["excluded"] = counts.total - counts.pool
    top = counts.tail(20)
    rest = counts.iloc[:-20].sum()
    top = pd.concat([pd.DataFrame([rest], index=[f"{len(counts) - 20} other repositories"]), top])
    fig, ax = plt.subplots(figsize=(6.5, 6))
    ax.barh(top.index, top.pool, color=POOL, label="candidate pool")
    ax.barh(top.index, top.excluded, left=top.pool, color=DROPPED, label="excluded")
    ax.set_xlabel("tasks")
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("F2. Tasks per repository (20 largest)", loc="left")
    fig.savefig(FIGURES / "F2_repositories.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    m = df.groupby("month").in_pool.agg(pool="sum", total="size")
    fig, ax = plt.subplots(figsize=(6, 2.6))
    ax.bar(m.index, m.pool, color=POOL, label="candidate pool")
    ax.bar(m.index, m.total - m.pool, bottom=m.pool, color=DROPPED, label="excluded")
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
                color=[POOL, DROPPED], label=["candidate pool", "excluded"])
        if hi > 20:
            ax.set_xscale("log")
        ax.axvline(pool[col].median(), color="black", lw=0.8, ls="--")
        ax.set_title(f"{label}\npool median {pool[col].median():g}", loc="left", fontsize=9)
        ax.set_ylabel("tasks")
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle("F4. Distributions of the main task features", x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(FIGURES / "F4_distributions.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    labels = {"issue_has_code": "code in issue", "issue_has_traceback": "traceback", "issue_has_link": "link",
              "issue_names_gold_file": "names a gold file", "issue_names_gold_function": "names a gold function",
              "has_hints": "has hints (hints_text)"}
    share = pd.DataFrame({"candidate pool": pool[list(labels)].mean(), "excluded": excl[list(labels)].mean()})
    share.index = [labels[i] for i in share.index]
    fig, ax = plt.subplots(figsize=(6, 3.2))
    y = np.arange(len(share))
    ax.barh(y + 0.2, share["candidate pool"], 0.4, color=POOL, label=f"candidate pool (n={len(pool)})")
    ax.barh(y - 0.2, share["excluded"], 0.4, color=DROPPED, label=f"excluded (n={len(excl)})")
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
    ax.set_title(f"F6. Issue length vs fix size (pool Spearman ρ = {rho:.2f})", loc="left")
    fig.savefig(FIGURES / "F6_issue_vs_fix_size.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    corr = pd.read_csv(TABLES / "T6_pool_spearman.csv", index_col=0)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=45, ha="right")
    ax.set_yticks(range(len(corr)), corr.index)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if abs(corr.values[i, j]) > 0.6 else "black")
    fig.colorbar(im, ax=ax, shrink=0.8, label="Spearman ρ")
    ax.set_title("F7. Feature correlations in the candidate pool", loc="left")
    fig.savefig(FIGURES / "F7_correlations.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    df = build()
    tables(df)
    figures(df)
    pool = df[df.in_pool]
    print(f"{len(df)} tasks, {int(df.gold_passes.sum())} gold passes, pool {len(pool)}; "
          f"{df.repo.nunique()} repositories ({pool.repo.nunique()} in the pool); "
          f"pool median gold lines {pool.gold_lines_changed.median():g}, F2P {pool.f2p_tests.median():g}")
    print(f"tables: {TABLES}\nfigures: {FIGURES}")


if __name__ == "__main__":
    main()
