"""Part 4, sample selection: the 274 gold-passing tasks in three outcome classes, and a simple analysis of each.

Outcome classes (from the agents' results on our server):

    both pass    mini-SWE-agent and ami-agent both pass
    one passes   exactly one agent passes (passing_agent says which)
    none pass    neither agent passes

It writes:

    both_pass.csv, one_passes.csv, none_pass.csv   the tasks of each class
    all_tasks_by_outcome.csv                        all 274 tasks with their class
    tables/T1_class_sizes.csv                       tasks per class (one passes split by agent)
    tables/T2_fix_size.csv                          gold fix size per class: medians and quartiles
    tables/T3_fix_size_bands.csv                    tasks per gold fix-size band and class
    tables/T4_repositories.csv                      tasks per repository and class
    tables/T5_pair_classes.csv                      patch-pair classes (part 3) per outcome class and pair type
    tables/T6_identical_groups.csv                  groups of identical patches per outcome class
    tables/T7_pairs_for_test_generation.csv         pairs left for differential test generation, by what they pair
    figures/F1_class_sizes.png ... F5_pairs_for_test_generation.png

    python main_experiment/task_agent_sampling/4_samples/sample_selection_process/build_outcome_classes.py

Run from the repository root. Needs 2_agents/tables/tasks_agents.csv, 4_samples/sample_pool/all_tasks_by_classes.csv,
pandas and matplotlib.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
PARTS = HERE.parents[1]
TABLES, FIGURES = HERE / "tables", HERE / "figures"
OUTCOMES = ["both pass", "one passes", "none pass"]
FILES = {"both pass": "both_pass", "one passes": "one_passes", "none pass": "none_pass"}
PAIRS = ["gold_x_mini", "gold_x_ami", "mini_x_ami"]
PAIR_NAMES = {p: p.replace("_x_", " × ") for p in PAIRS}
PAIR_CLASSES = ["exact", "Type-1", "same change, other place", "Type-2", "different", "empty patch"]
NO_GENERATION = {"exact", "Type-1", "empty patch"}
PAIR_COLORS = {"exact": "#1a365d", "Type-1": "#3182ce", "same change, other place": "#90cdf4", "Type-2": "#ed8936",
               "different": "#cbd5e0", "empty patch": "#fc8181"}
BANDS = ["0 (no .py change)", "1-5", "6-15", "16-50", "51-150", ">150"]
KINDS = ["both patches pass", "one passes, one fails", "both patches fail"]
KIND_COLORS = dict(zip(KINDS, ["#38a169", "#ed8936", "#e53e3e"]))


def load() -> pd.DataFrame:
    agents = pd.read_csv(PARTS / "2_agents/tables/tasks_agents.csv")
    pool = pd.read_csv(PARTS / "4_samples/sample_pool/all_tasks_by_classes.csv")
    t = agents.rename(columns={"instance_id": "task_id"}).merge(pool, on="task_id", validate="1:1")
    passes = t.mini.astype(int) + t.ami.astype(int)
    t["outcome_class"] = passes.map({2: "both pass", 1: "one passes", 0: "none pass"})
    t["passing_agent"] = t.apply(lambda r: "mini" if r.mini and not r.ami else "ami" if r.ami and not r.mini else "",
                                 axis=1)
    for agent in ("mini", "ami"):
        t[f"{agent}_result"] = t[agent].map({True: "pass", False: "fail"})
    t["gold_result"] = "pass"
    return t[["task_id", "repo", "outcome_class", "passing_agent", "gold_result", "mini_result", "ami_result", *PAIRS,
              "identical_groups", "gold_lines_changed", "gold_source_files", "gold_hunks", "band"]]


def pair_rows(tasks: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in tasks.itertuples(index=False):
        r = r._asdict()
        for p in PAIRS:
            a, b = p.split("_x_")
            n = (r[f"{a}_result"] == "pass") + (r[f"{b}_result"] == "pass")
            rows.append({"task_id": r["task_id"], "outcome_class": r["outcome_class"], "pair": PAIR_NAMES[p],
                         "pair_class": r[p], "kind": KINDS[2 - n]})
    return pd.DataFrame(rows)


def tables(tasks: pd.DataFrame, pairs: pd.DataFrame) -> None:
    TABLES.mkdir(exist_ok=True)
    t1 = tasks.groupby("outcome_class").size().reindex(OUTCOMES).rename("tasks").to_frame()
    t1["share"] = (t1.tasks / len(tasks)).round(3)
    t1["only mini passes"] = [int((tasks[tasks.outcome_class == c].passing_agent == "mini").sum()) for c in OUTCOMES]
    t1["only ami passes"] = [int((tasks[tasks.outcome_class == c].passing_agent == "ami").sum()) for c in OUTCOMES]
    t1.to_csv(TABLES / "T1_class_sizes.csv")

    size = tasks.assign(group=tasks.outcome_class.where(tasks.passing_agent == "",
                                                        "one passes: " + tasks.passing_agent))
    order = ["both pass", "one passes: mini", "one passes: ami", "none pass"]
    rows = []
    for g in order + ["all"]:
        sub = size if g == "all" else size[size.group == g]
        row = {"group": g, "tasks": len(sub)}
        for col in ("gold_lines_changed", "gold_source_files", "gold_hunks"):
            q = sub[col].quantile([0.25, 0.5, 0.75])
            row |= {f"{col}_median": q[0.5], f"{col}_q1": q[0.25], f"{col}_q3": q[0.75]}
        rows.append(row)
    pd.DataFrame(rows).to_csv(TABLES / "T2_fix_size.csv", index=False)

    pd.crosstab(tasks.band, tasks.outcome_class).reindex(index=BANDS, columns=OUTCOMES, fill_value=0) \
        .rename_axis("gold lines changed").to_csv(TABLES / "T3_fix_size_bands.csv")

    t4 = pd.crosstab(tasks.repo, tasks.outcome_class).reindex(columns=OUTCOMES, fill_value=0)
    t4["all"] = t4.sum(axis=1)
    t4.sort_values(["all", "both pass"], ascending=False).to_csv(TABLES / "T4_repositories.csv")

    t5 = pd.crosstab([pairs.outcome_class, pairs.pair], pairs.pair_class).reindex(
        index=pd.MultiIndex.from_product([OUTCOMES, PAIR_NAMES.values()]), columns=PAIR_CLASSES, fill_value=0)
    t5.insert(0, "pairs", t5.sum(axis=1))
    t5["identical (exact + Type-1)"] = t5["exact"] + t5["Type-1"]
    t5.index.names = ["outcome_class", "pair"]
    t5.to_csv(TABLES / "T5_pair_classes.csv")

    t6 = pd.crosstab(tasks.identical_groups, tasks.outcome_class).reindex(columns=OUTCOMES, fill_value=0)
    t6["all"] = t6.sum(axis=1)
    t6.sort_values("all", ascending=False).to_csv(TABLES / "T6_identical_groups.csv")

    kept = pairs[~pairs.pair_class.isin(NO_GENERATION)]
    t7 = pd.crosstab([kept.outcome_class, kept.pair], kept.kind).reindex(
        index=pd.MultiIndex.from_product([OUTCOMES, PAIR_NAMES.values()]), columns=KINDS, fill_value=0)
    t7.insert(0, "pairs kept", t7.sum(axis=1))
    t7.insert(0, "pairs", pairs.groupby(["outcome_class", "pair"]).size().reindex(t7.index))
    t7.index.names = ["outcome_class", "pair"]
    t7.to_csv(TABLES / "T7_pairs_for_test_generation.csv")


def stacked(ax, counts: pd.DataFrame, colors: dict, labels: list[str], min_label: int = 4) -> None:
    left = pd.Series(0, index=counts.index, dtype=float)
    for c in counts.columns:
        v = counts[c]
        if not v.any():
            continue
        ax.barh(labels, v, left=left, color=colors[c], label=c, edgecolor="white", linewidth=0.5)
        for y, (x0, w) in enumerate(zip(left, v)):
            if w >= min_label:
                dark = colors[c] in ("#1a365d", "#3182ce", "#38a169", "#e53e3e")
                ax.text(x0 + w / 2, y, f"{w:.0f}", ha="center", va="center", fontsize=7.5,
                        color="white" if dark else "black")
        left += v
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)


def figures(tasks: pd.DataFrame, pairs: pd.DataFrame) -> None:
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9})

    counts = pd.DataFrame({"both agents": [(tasks.outcome_class == "both pass").sum(), 0, 0],
                           "mini only": [0, (tasks.passing_agent == "mini").sum(), 0],
                           "ami only": [0, (tasks.passing_agent == "ami").sum(), 0],
                           "no agent": [0, 0, (tasks.outcome_class == "none pass").sum()]}, index=OUTCOMES)
    colors = {"both agents": "#38a169", "mini only": "#d69e2e", "ami only": "#dd6b20", "no agent": "#e53e3e"}
    fig, ax = plt.subplots(figsize=(6.5, 2.0))
    stacked(ax, counts, colors, [f"{c} ({n})" for c, n in zip(OUTCOMES, counts.sum(axis=1))])
    ax.set_xlabel(f"tasks (of {len(tasks)})")
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.35))
    ax.set_title("F1. Tasks per outcome class (which agent passes)", loc="left", fontsize=10)
    fig.savefig(FIGURES / "F1_class_sizes.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    bands = pd.crosstab(tasks.outcome_class, tasks.band).reindex(index=OUTCOMES, columns=BANDS, fill_value=0)
    share = bands.div(bands.sum(axis=1), axis=0) * 100
    band_colors = dict(zip(BANDS, ["#e2e8f0", "#c6f6d5", "#9ae6b4", "#f6e05e", "#ed8936", "#c53030"]))
    fig, ax = plt.subplots(figsize=(6.5, 2.2))
    stacked(ax, share, band_colors, [f"{c} ({n})" for c, n in zip(OUTCOMES, bands.sum(axis=1))],
            min_label=6)
    ax.set_xlabel("% of the class's tasks")
    ax.legend(title="gold lines changed", frameon=False, fontsize=7.5, title_fontsize=8, ncol=6,
              loc="upper center", bbox_to_anchor=(0.45, -0.35))
    ax.set_title("F2. Size of the gold fix per outcome class", loc="left", fontsize=10)
    fig.savefig(FIGURES / "F2_fix_size.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(10, 2.6), sharey=True)
    for ax, p in zip(axes, PAIR_NAMES.values()):
        sub = pairs[pairs.pair == p]
        c = pd.crosstab(sub.outcome_class, sub.pair_class).reindex(index=OUTCOMES, columns=PAIR_CLASSES, fill_value=0)
        stacked(ax, c, PAIR_COLORS, [f"{o} ({n})" for o, n in zip(OUTCOMES, c.sum(axis=1))])
        ax.set_title(p, loc="left")
        ax.set_xlabel("tasks")
    fig.suptitle("F3. How the two patches of each pair compare (part 3 classes), per outcome class", x=0.02,
                 ha="left", fontsize=10)
    fig.tight_layout()
    legend = {label: h for ax in axes for h, label in zip(*ax.get_legend_handles_labels())}
    shown = [c for c in PAIR_CLASSES if c in legend]
    fig.legend([legend[c] for c in shown], shown, frameon=False, fontsize=8, ncol=len(shown), loc="upper center",
               bbox_to_anchor=(0.5, 0.0))
    fig.savefig(FIGURES / "F3_pair_classes.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    groups = pd.crosstab(tasks.outcome_class, tasks.identical_groups).reindex(index=OUTCOMES, fill_value=0)
    group_order = ["{gold, mini, ami}", "{gold, ami} {mini}", "{gold, mini} {ami}", "{mini, ami} {gold}",
                   "all different"]
    groups = groups.reindex(columns=[g for g in group_order if g in groups.columns], fill_value=0)
    group_colors = dict(zip(group_order, ["#1a365d", "#3182ce", "#63b3ed", "#9f7aea", "#cbd5e0"]))
    fig, ax = plt.subplots(figsize=(6.5, 2.2))
    stacked(ax, groups, group_colors, [f"{c} ({n})" for c, n in zip(OUTCOMES, groups.sum(axis=1))])
    ax.set_xlabel("tasks")
    ax.legend(frameon=False, fontsize=7.5, ncol=3, loc="upper center", bbox_to_anchor=(0.45, -0.35))
    ax.set_title("F4. Which patches of a task are identical (exact or Type-1), per outcome class", loc="left",
                 fontsize=10)
    fig.savefig(FIGURES / "F4_identical_groups.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    kept = pairs[~pairs.pair_class.isin(NO_GENERATION)]
    c = pd.crosstab(kept.outcome_class, kept.kind).reindex(index=OUTCOMES, columns=KINDS, fill_value=0)
    total = pairs.groupby("outcome_class").size().reindex(OUTCOMES)
    fig, ax = plt.subplots(figsize=(6.5, 2.2))
    stacked(ax, c, KIND_COLORS, [f"{o} ({k} of {n})" for o, k, n in zip(OUTCOMES, c.sum(axis=1), total)])
    ax.set_xlabel("pairs left for differential test generation")
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.45, -0.35))
    ax.set_title("F5. Pairs left for differential test generation, by the outcome of their two patches", loc="left",
                 fontsize=10)
    fig.savefig(FIGURES / "F5_pairs_for_test_generation.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    tasks = load()
    tasks.to_csv(HERE / "all_tasks_by_outcome.csv", index=False)
    for cls, name in FILES.items():
        sub = tasks[tasks.outcome_class == cls]
        sub.to_csv(HERE / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(sub)} tasks")
    pairs = pair_rows(tasks)
    tables(tasks, pairs)
    figures(tasks, pairs)
    print(pd.read_csv(TABLES / "T1_class_sizes.csv").to_string(index=False))
    print(f"tables: {TABLES}\nfigures: {FIGURES}")


if __name__ == "__main__":
    main()
