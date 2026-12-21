"""Part 2 of task_agent_sampling: mini-SWE-agent and ami-agent on the 274 tasks whose gold patch passes.

Results: patches_after_evaluation.csv (mini-SWE-agent, ami-agent final on our server).
Patches: gold (dataset), mini-SWE-agent (preds.json), ami-agent normalized as evaluated (published patch + the
swe-patch-evaluator rules). Task features: part 1 (1_tasks/tables/tasks.csv; run part 1 first).

    python main_experiment/task_agent_sampling/2_agents/analyse_agents.py      # from the repository root

Needs pandas, matplotlib and scipy. Writes tables/ and figures/ next to this file.
"""
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "swe-patch-evaluator"))
sys.path.insert(0, str(HERE.parent / "1_tasks"))
from analyse_tasks import file_kind  # noqa: E402
from swe_patch_evaluator.normalize import normalize, split_files  # noqa: E402

PREP = ROOT / "main_experiment/data_preparation"
TASKS = HERE.parent / "1_tasks/tables/tasks.csv"
TABLES, FIGURES = HERE / "tables", HERE / "figures"
CATS = ["both pass", "mini only", "ami only", "both fail"]
CAT_COLORS = {"both pass": "#2f855a", "mini only": "#805ad5", "ami only": "#d69e2e", "both fail": "#c53030"}
AGENT_COLORS = {"gold": "#4a5568", "mini": "#805ad5", "ami": "#d69e2e"}
BANDS = ["0 (no .py change)", "1-5", "6-15", "16-50", "51-150", ">150"]


def band(lines: pd.Series) -> pd.Series:
    return pd.cut(lines, [-1, 0, 5, 15, 50, 150, np.inf], labels=BANDS)


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return np.nan, np.nan
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def line_set(diff: str) -> set[tuple[str, str]]:
    return {(l[0], l[1:].strip()) for l in diff.splitlines()
            if l[:1] in "+-" and not l.startswith(("+++", "---")) and l[1:].strip()}


def patch_profile(patch: str) -> dict:
    files = [(b, file_kind(b), d) for _, b, d in split_files(patch or "")]
    src = [(b, d) for b, k, d in files if k == "source"]
    lines = [l for _, d in src for l in d.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    return {"files": len(files), "source_files": len(src), "lines": len(lines),
            "touches_tests": any(k == "test" for _, k, _ in files),
            "_src_files": {b for b, _ in src}, "_lines": line_set("".join(d for _, d in src))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else np.nan


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    tasks = pd.read_csv(TASKS)
    tasks = tasks[tasks.gold_passes].copy()
    res = pd.read_csv(PREP / "patches_after_evaluation.csv").set_index("task_id")
    ds = {json.loads(l)["instance_id"]: json.loads(l) for l in (ROOT / "dataset/SWE-bench-Live_lite/lite.jsonl").open()}
    mini_p = json.loads((PREP / "before_evaluation/mini-swe-agent_gpt-6.1-sol/preds/preds.json").read_text())
    ami_p = json.loads((PREP / "before_evaluation/ami-agent/preds/preds.json").read_text())
    final = pd.read_csv(PREP / "after_evaluation/ami-agent/3_final/outcomes.csv").set_index("instance_id")
    tasks["mini"] = tasks.instance_id.map(res["mini"]).astype(bool)
    tasks["ami"] = tasks.instance_id.map(res["ami"]).astype(bool)
    tasks["category"] = np.select([tasks.mini & tasks.ami, tasks.mini, tasks.ami], CATS[:3], CATS[3])
    tasks["band"] = band(tasks.gold_lines_changed)
    tasks["ami_reason"] = tasks.instance_id.map(final["reason"])
    patches = []
    for t in tasks.instance_id:
        gold = patch_profile(ds[t]["patch"])
        ami_patch, _ = normalize(ami_p[t]["model_patch"] or "", True, "overlapping", ds[t]["test_patch"])
        prof = {"gold": gold, "mini": patch_profile(mini_p[t]["model_patch"] or ""), "ami": patch_profile(ami_patch)}
        for agent in ("gold", "mini", "ami"):
            p = prof[agent]
            row = {"instance_id": t, "agent": agent, "is_empty": p["lines"] == 0 and p["files"] == 0,
                   **{k: v for k, v in p.items() if not k.startswith("_")}}
            if agent != "gold":
                row |= {
                    "resolved": bool(tasks.loc[tasks.instance_id == t, agent].iloc[0]),
                    "size_ratio_to_gold": p["lines"] / gold["lines"] if gold["lines"] else np.nan,
                    "touches_a_gold_file": bool(p["_src_files"] & gold["_src_files"]),
                    "covers_all_gold_files": gold["_src_files"] <= p["_src_files"] if gold["_src_files"] else np.nan,
                    "extra_files": len(p["_src_files"] - gold["_src_files"]),
                    "file_jaccard_gold": jaccard(p["_src_files"], gold["_src_files"]),
                    "line_jaccard_gold": jaccard(p["_lines"], gold["_lines"]),
                }
                row["same_lines_as_gold"] = row["line_jaccard_gold"] == 1
            patches.append(row)
        mini, ami = prof["mini"], prof["ami"]
        idx = tasks.instance_id == t
        tasks.loc[idx, "mini_ami_file_jaccard"] = jaccard(mini["_src_files"], ami["_src_files"])
        tasks.loc[idx, "mini_ami_line_jaccard"] = jaccard(mini["_lines"], ami["_lines"])
    tasks["mini_ami_same_lines"] = tasks.mini_ami_line_jaccard == 1
    return tasks.reset_index(drop=True), pd.DataFrame(patches)


def test_numeric(df: pd.DataFrame, col: str) -> float:
    groups = [g[col].dropna() for _, g in df.groupby("category") if len(g[col].dropna())]
    return stats.kruskal(*groups).pvalue


def test_share(df: pd.DataFrame, col: str) -> float:
    t = pd.crosstab(df.category, df[col])
    return stats.chi2_contingency(t).pvalue if t.shape[1] == 2 else np.nan


def tables(tasks: pd.DataFrame, patches: pd.DataFrame) -> None:
    TABLES.mkdir(exist_ok=True)
    tasks.to_csv(TABLES / "tasks_agents.csv", index=False)
    patches.to_csv(TABLES / "patches.csv", index=False)

    n = len(tasks)
    rows = []
    for c in CATS:
        g = tasks[tasks.category == c]
        rows.append({"category": c, "tasks": len(g), "share": round(len(g) / n, 3),
                     "repositories": g.repo.nunique(), "ami_empty_patch": int((g.ami_reason == "empty_patch").sum())})
    pd.DataFrame(rows).to_csv(TABLES / "T1_categories.csv", index=False)

    agree = pd.crosstab(tasks.mini.map({True: "mini resolved", False: "mini not"}),
                        tasks.ami.map({True: "ami resolved", False: "ami not"}))
    b, c = int((tasks.mini & ~tasks.ami).sum()), int((~tasks.mini & tasks.ami).sum())
    mc = stats.binomtest(b, b + c).pvalue
    agree.to_csv(TABLES / "T2_agreement.csv")
    rates = []
    for a in ("mini", "ami"):
        k = int(tasks[a].sum())
        lo, hi = wilson(k, n)
        rates.append({"agent": a, "resolved": k, "of": n, "rate": round(k / n, 3), "ci95_low": round(lo, 3),
                      "ci95_high": round(hi, 3)})
    rates.append({"agent": f"McNemar exact p (mini only {b}, ami only {c})", "resolved": None, "of": None,
                  "rate": round(mc, 6), "ci95_low": None, "ci95_high": None})
    pd.DataFrame(rates).to_csv(TABLES / "T2_rates.csv", index=False)

    by_repo = tasks.groupby("repo").agg(tasks=("instance_id", "size"), mini=("mini", "mean"), ami=("ami", "mean"),
                                        **{c.replace(" ", "_"): ("category", lambda s, c=c: int((s == c).sum()))
                                           for c in CATS}).round(2).sort_values("tasks", ascending=False)
    by_repo.to_csv(TABLES / "T3_repositories.csv")

    numeric = ["gold_lines_changed", "gold_source_files", "gold_hunks", "f2p_tests", "issue_words", "hints_words"]
    shares = ["issue_has_code", "issue_has_traceback", "issue_names_gold_file", "issue_names_gold_function",
              "has_hints"]
    rows = []
    for col in numeric:
        r = {"feature": col, "statistic": "median"}
        r |= {c: tasks.loc[tasks.category == c, col].median() for c in CATS}
        r["p"] = test_numeric(tasks, col)
        rows.append(r)
    for col in shares:
        r = {"feature": col, "statistic": "share"}
        r |= {c: round(tasks.loc[tasks.category == c, col].mean(), 3) for c in CATS}
        r["p"] = test_share(tasks, col)
        rows.append(r)
    out = pd.DataFrame(rows)
    out["p"] = out["p"].round(5)
    out.to_csv(TABLES / "T4_category_features.csv", index=False)

    ct = pd.crosstab(tasks.band, tasks.category).reindex(index=BANDS, columns=CATS, fill_value=0)
    pct = ct.div(ct.sum(axis=1), axis=0).round(3).add_suffix(" (row share)")
    pd.concat([ct, ct.sum(axis=1).rename("tasks"), pct], axis=1).to_csv(TABLES / "T5_category_by_fix_size.csv")

    rows = []
    for b_ in BANDS:
        g = tasks[tasks.band == b_]
        r = {"band": b_, "tasks": len(g)}
        for a in ("mini", "ami"):
            k = int(g[a].sum())
            lo, hi = wilson(k, len(g))
            r |= {f"{a}_rate": round(k / len(g), 3) if len(g) else np.nan, f"{a}_ci95": f"{lo:.2f}-{hi:.2f}"}
        rows.append(r)
    pd.DataFrame(rows).to_csv(TABLES / "T6_resolution_by_fix_size.csv", index=False)

    ag = patches[patches.agent != "gold"].copy()
    summary_cols = {"is_empty": "mean", "source_files": "median", "lines": "median", "size_ratio_to_gold": "median",
                    "touches_tests": "mean", "touches_a_gold_file": "mean", "covers_all_gold_files": "mean",
                    "extra_files": "mean", "file_jaccard_gold": "median", "line_jaccard_gold": "median",
                    "same_lines_as_gold": "sum"}
    prof = ag.groupby(["agent", "resolved"]).agg(tasks=("instance_id", "size"), **{
        k: (k, f) for k, f in summary_cols.items()}).round(3)
    overall = ag.groupby("agent").agg(tasks=("instance_id", "size"), **{k: (k, f) for k, f in summary_cols.items()})
    overall = overall.round(3).assign(resolved="all").set_index("resolved", append=True)
    gold = patches[patches.agent == "gold"]
    gold_row = pd.DataFrame([{"tasks": len(gold), "is_empty": gold.is_empty.mean(), "source_files": gold.source_files.median(),
                              "lines": gold.lines.median(), "touches_tests": gold.touches_tests.mean()}],
                            index=pd.MultiIndex.from_tuples([("gold", "all")], names=["agent", "resolved"])).round(3)
    pd.concat([gold_row, overall, prof]).to_csv(TABLES / "T7_patch_profiles.csv")

    pair = tasks.groupby("category").agg(tasks=("instance_id", "size"),
                                         file_jaccard_median=("mini_ami_file_jaccard", "median"),
                                         line_jaccard_median=("mini_ami_line_jaccard", "median"),
                                         same_lines=("mini_ami_same_lines", "sum")).reindex(CATS).round(3)
    cat = tasks.set_index("instance_id").category
    for a in ("mini", "ami"):
        s = ag[ag.agent == a].set_index("instance_id").line_jaccard_gold
        pair[f"{a}_gold_line_jaccard_median"] = s.groupby(cat.reindex(s.index)).median().reindex(CATS).round(3)
    pair.to_csv(TABLES / "T8_pair_similarity_by_category.csv")


def figures(tasks: pd.DataFrame, patches: pd.DataFrame) -> None:
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    n = len(tasks)

    counts = tasks.category.value_counts().reindex(CATS)
    fig, ax = plt.subplots(figsize=(6, 2.4))
    ax.barh(CATS[::-1], counts[::-1], color=[CAT_COLORS[c] for c in CATS[::-1]])
    for y, v in enumerate(counts[::-1]):
        ax.text(v + 2, y, f"{v} ({v / n:.0%})", va="center")
    ax.set_xlim(0, counts.max() * 1.25)
    ax.set_xlabel("tasks")
    ax.set_title(f"F1. Outcome categories of mini-SWE-agent and ami-agent ({n} tasks)", loc="left")
    fig.savefig(FIGURES / "F1_categories.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    r = pd.read_csv(TABLES / "T6_resolution_by_fix_size.csv")
    r = r[r.tasks >= 10]
    fig, ax = plt.subplots(figsize=(6, 3.2))
    x = np.arange(len(r))
    for off, a in [(-0.08, "mini"), (0.08, "ami")]:
        lo = r[f"{a}_ci95"].str.split("-").str[0].astype(float)
        hi = r[f"{a}_ci95"].str.split("-").str[1].astype(float)
        ax.errorbar(x + off, r[f"{a}_rate"], yerr=[r[f"{a}_rate"] - lo, hi - r[f"{a}_rate"]], fmt="o-",
                    color=AGENT_COLORS[a], capsize=3, label=a)
    ax.set_xticks(x, [f"{b}\n(n={t})" for b, t in zip(r.band, r.tasks)])
    ax.set(ylim=(0, 1), ylabel="share resolved (95% CI)", xlabel="gold fix: changed source lines")
    ax.legend(frameon=False)
    ax.set_title("F2. Resolution rate by size of the gold fix", loc="left")
    fig.savefig(FIGURES / "F2_resolution_by_fix_size.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    ct = pd.crosstab(tasks.band, tasks.category).reindex(index=BANDS, columns=CATS, fill_value=0)
    ct = ct[ct.sum(axis=1) >= 10]
    share = ct.div(ct.sum(axis=1), axis=0)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    left = np.zeros(len(share))
    for c in CATS:
        ax.barh(share.index, share[c], left=left, color=CAT_COLORS[c], label=c)
        left += share[c].values
    ax.set_yticks(range(len(share)), [f"{b} (n={t})" for b, t in zip(share.index, ct.sum(axis=1))])
    ax.invert_yaxis()
    ax.set_xlabel("share of tasks")
    ax.set_ylabel("gold fix: changed source lines")
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.18))
    ax.set_title("F3. Outcome category by size of the gold fix", loc="left")
    fig.savefig(FIGURES / "F3_category_by_fix_size.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    panels = [("gold_lines_changed", "gold fix: changed source lines"), ("f2p_tests", "FAIL_TO_PASS tests"),
              ("issue_words", "issue length (words)"), ("gold_source_files", "gold fix: source files")]
    fig, axes = plt.subplots(2, 2, figsize=(7.5, 5.2))
    for ax, (col, label) in zip(axes.flat, panels):
        data = [tasks.loc[tasks.category == c, col].clip(lower=1) for c in CATS]
        bp = ax.boxplot(data, patch_artist=True, widths=0.6, showfliers=True,
                        flierprops={"markersize": 2, "alpha": 0.5})
        for patch, c in zip(bp["boxes"], CATS):
            patch.set_facecolor(CAT_COLORS[c])
            patch.set_alpha(0.75)
        ax.set_yscale("log")
        ax.set_xticks(range(1, 5), [c.replace(" ", "\n") for c in CATS])
        ax.set_title(f"{label} (Kruskal–Wallis p = {test_numeric(tasks, col):.3g})", loc="left", fontsize=8.5)
    fig.suptitle("F4. Task features by outcome category", x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(FIGURES / "F4_category_features.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    ag = patches[patches.agent != "gold"].merge(patches[patches.agent == "gold"][["instance_id", "lines"]],
                                                on="instance_id", suffixes=("", "_gold"))
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.6), sharex=True, sharey=True)
    for ax, a in zip(axes, ("mini", "ami")):
        g = ag[(ag.agent == a) & ~ag.is_empty]
        for res, mk, lab in [(True, "o", "resolved"), (False, "x", "not resolved")]:
            h = g[g.resolved == res]
            ax.scatter(h.lines_gold.clip(lower=1), h.lines.clip(lower=1), s=12, marker=mk, alpha=0.65,
                       color=AGENT_COLORS[a] if res else "#718096", label=lab)
        lim = [1, max(ag.lines.max(), ag.lines_gold.max()) * 1.5]
        ax.plot(lim, lim, color="black", lw=0.6, ls="--")
        ax.set(xscale="log", yscale="log", xlabel="gold: changed source lines", title=f"{a} (median ratio "
               f"{g.size_ratio_to_gold.median():.2f} of gold)")
        ax.legend(frameon=False, fontsize=8)
    axes[0].set_ylabel("agent: changed source lines")
    fig.suptitle("F5. Patch size against the gold fix (dashed: same size)", x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(FIGURES / "F5_patch_size_vs_gold.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    ag = patches[(patches.agent != "gold") & ~patches.is_empty].copy()
    ag["has_extra_files"] = ag.extra_files > 0
    measures = {"touches_a_gold_file": "touches a gold file", "covers_all_gold_files": "covers all gold files",
                "has_extra_files": "changes source files\nthe gold fix does not"}
    fig, ax = plt.subplots(figsize=(6.5, 3))
    y = np.arange(len(measures))
    width = 0.2
    for i, (a, res) in enumerate([("mini", True), ("mini", False), ("ami", True), ("ami", False)]):
        g = ag[(ag.agent == a) & (ag.resolved == res)]
        vals = [g[m].astype(float).mean() for m in measures]
        ax.barh(y + (1.5 - i) * width, vals, width, color=AGENT_COLORS[a], alpha=1 if res else 0.45,
                label=f"{a}, {'resolved' if res else 'not resolved'} (n={len(g)})")
    ax.set_yticks(y, measures.values())
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of non-empty patches")
    ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=2)
    ax.set_title("F6. Where the agents' patches go, relative to the gold fix", loc="left")
    fig.savefig(FIGURES / "F6_localization.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(9, 3.2), sharey=True)
    series = [("mini vs gold", patches[patches.agent == "mini"].set_index("instance_id").line_jaccard_gold),
              ("ami vs gold", patches[patches.agent == "ami"].set_index("instance_id").line_jaccard_gold),
              ("mini vs ami", tasks.set_index("instance_id").mini_ami_line_jaccard)]
    for ax, (title, s) in zip(axes, series):
        data = [s.reindex(tasks.loc[tasks.category == c, "instance_id"]).dropna() for c in CATS]
        bp = ax.boxplot(data, patch_artist=True, widths=0.6, flierprops={"markersize": 2, "alpha": 0.5})
        for patch, c in zip(bp["boxes"], CATS):
            patch.set_facecolor(CAT_COLORS[c])
            patch.set_alpha(0.75)
        ax.set_xticks(range(1, 5), [c.replace(" ", "\n") for c in CATS])
        ax.set_title(title, loc="left")
    axes[0].set_ylabel("Jaccard of changed source lines")
    fig.suptitle("F7. How similar the patches are, by outcome category", x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(FIGURES / "F7_similarity.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    rep = pd.read_csv(TABLES / "T3_repositories.csv", index_col=0)
    rep = rep[rep.tasks >= 5].sort_values("tasks")
    fig, ax = plt.subplots(figsize=(6, 0.28 * len(rep) + 1))
    y = np.arange(len(rep))
    ax.hlines(y, rep[["mini", "ami"]].min(axis=1), rep[["mini", "ami"]].max(axis=1), color="#cbd5e0")
    for a in ("mini", "ami"):
        ax.scatter(rep[a], y, color=AGENT_COLORS[a], label=a, zorder=3, s=22)
    ax.set_yticks(y, [f"{r} ({t})" for r, t in zip(rep.index, rep.tasks)])
    ax.set_xlim(-0.03, 1.03)
    ax.set_xlabel("share resolved")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("F8. Resolution rate per repository (repositories with 5+ tasks)", loc="left")
    fig.savefig(FIGURES / "F8_repositories.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    tasks, patches = build()
    tables(tasks, patches)
    figures(tasks, patches)
    c = tasks.category.value_counts().reindex(CATS)
    print(f"{len(tasks)} tasks: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    print(f"tables: {TABLES}\nfigures: {FIGURES}")


if __name__ == "__main__":
    main()
