"""Part 4: the sample pool. Every CSV and plot in this folder is made by this script.

From part 3 (3_patches/tables/pairs.csv and tasks_groups.csv) it writes:

    <class>.csv                   one file per patch class: task_id, gold, mini, ami; a cell names the other patch(es)
                                  that this patch forms a pair of the class with; an empty cell means no such pair
    all_tasks_by_classes.csv      all 274 tasks: the class of each pair and the groups of identical patches
    figures/pool_sizes.png        pairs and tasks per class, and whether the class goes to differential test generation
    figures/identical_groups.png  tasks per group of identical patches

    python main_experiment/task_agent_sampling/4_samples/sample_pool/build_sample_pool.py      # from the repository root

Needs part 3's tables, pandas and matplotlib.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
PART3 = HERE.parents[1] / "3_patches/tables"
FIGURES = HERE / "figures"
PATCHES = ["gold", "mini", "ami"]
PAIRS = ["gold × mini", "gold × ami", "mini × ami"]
FILES = {"exact": "exact", "Type-1": "type1", "same change, other place": "same_change_other_place",
         "Type-2": "type2", "different": "different", "empty patch": "empty_patch"}
DIFFERENTIAL = {"same change, other place", "Type-2", "different"}
KEPT, EXCLUDED = "#3182ce", "#cbd5e0"


def class_table(pairs: pd.DataFrame, cls: str, order: list[str]) -> pd.DataFrame:
    rows = {}
    for r in pairs[pairs["class"] == cls].itertuples():
        a, b = r.pair.split(" × ")
        row = rows.setdefault(r.instance_id, {p: [] for p in PATCHES})
        row[a].append(b)
        row[b].append(a)
    return pd.DataFrame([{"task_id": t, **{p: " ".join(sorted(rows[t][p], key=PATCHES.index)) for p in PATCHES}}
                         for t in order if t in rows], columns=["task_id", *PATCHES])


def all_tasks(pairs: pd.DataFrame, order: list[str]) -> pd.DataFrame:
    wide = pairs.pivot(index="instance_id", columns="pair", values="class").reindex(index=order, columns=PAIRS)
    wide.columns = [c.replace(" × ", "_x_") for c in wide.columns]
    groups = pd.read_csv(PART3 / "tasks_groups.csv").set_index("instance_id").groups
    return wide.assign(identical_groups=groups).rename_axis("task_id")


def plot_pool_sizes(sizes: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9, 2.8), sharey=True)
    colors = [KEPT if c in DIFFERENTIAL else EXCLUDED for c in sizes.index]
    for ax, col, label in zip(axes, ["pairs", "tasks"],
                              [f"pairs (of {sizes.pairs.sum()})", "tasks with at least one such pair (of 274)"]):
        ax.barh(sizes.index, sizes[col], color=colors)
        for y, v in enumerate(sizes[col]):
            ax.text(v + 5, y, str(v), va="center", fontsize=8)
        ax.set_xlim(0, sizes[col].max() * 1.15)
        ax.set_xlabel(label)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].invert_yaxis()
    fig.suptitle("Size of the sample pool per class", x=0.02, ha="left", fontsize=10)
    fig.tight_layout()
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=KEPT), plt.Rectangle((0, 0), 1, 1, color=EXCLUDED)],
               labels=["differential test generation", "no differential test generation"], frameon=False, fontsize=8, ncol=2,
               loc="upper center", bbox_to_anchor=(0.5, 0.0))
    fig.savefig(FIGURES / "pool_sizes.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_identical_groups(groups: pd.Series) -> None:
    counts = groups.value_counts().sort_values()
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    ax.barh(counts.index, counts.values, color=[EXCLUDED if g == "all different" else KEPT for g in counts.index])
    for y, v in enumerate(counts.values):
        ax.text(v + 2, y, f"{v} ({v / counts.sum():.0%})", va="center", fontsize=8)
    ax.set_xlim(0, counts.max() * 1.18)
    ax.set_xlabel(f"tasks (of {counts.sum()})")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Which patches of a task are identical (exact or Type-1)", loc="left", fontsize=10)
    fig.savefig(FIGURES / "identical_groups.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    pairs = pd.read_csv(PART3 / "pairs.csv")
    order = pairs.instance_id.drop_duplicates().tolist()
    FIGURES.mkdir(exist_ok=True)
    sizes = []
    for cls, name in FILES.items():
        table = class_table(pairs, cls, order)
        table.to_csv(HERE / f"{name}.csv", index=False)
        sizes.append({"class": cls, "pairs": int((pairs["class"] == cls).sum()), "tasks": len(table)})
        print(f"{name}.csv: {len(table)} tasks, {sizes[-1]['pairs']} pairs")
    tasks = all_tasks(pairs, order)
    tasks.to_csv(HERE / "all_tasks_by_classes.csv")
    print(f"all_tasks_by_classes.csv: {len(tasks)} tasks")
    plot_pool_sizes(pd.DataFrame(sizes).set_index("class"))
    plot_identical_groups(tasks.identical_groups)
    print(f"figures: {FIGURES}")


if __name__ == "__main__":
    main()
