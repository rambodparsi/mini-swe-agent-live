"""Part 4: one CSV per patch class from part 3, the pool to sample from, and all_tasks_by_classes.csv with the class
of every pair of every task.

Each file has the columns task_id, gold, mini, ami. A cell names the other patch(es) that this patch forms a pair of
the class with; an empty cell means the patch is in no pair of this class. Example: in Type-1.csv, gold = "ami" and
ami = "gold" means gold × ami is a Type-1 pair.

    python main_experiment/task_agent_sampling/4_samples/sample_pool/build_sample_pool.py      # from the repository root
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
PAIRS = HERE.parents[1] / "3_patches/tables/pairs.csv"
PATCHES = ["gold", "mini", "ami"]
FILES = {"exact": "exact", "Type-1": "type1", "same change, other place": "same_change_other_place",
         "Type-2": "type2", "different": "different", "empty patch": "empty_patch"}


def main():
    pairs = pd.read_csv(PAIRS)
    order = pairs.instance_id.drop_duplicates().tolist()
    for cls, name in FILES.items():
        rows = {}
        for r in pairs[pairs["class"] == cls].itertuples():
            a, b = r.pair.split(" × ")
            row = rows.setdefault(r.instance_id, {p: [] for p in PATCHES})
            row[a].append(b)
            row[b].append(a)
        table = pd.DataFrame([{"task_id": t, **{p: " ".join(sorted(rows[t][p], key=PATCHES.index)) for p in PATCHES}}
                              for t in order if t in rows], columns=["task_id", *PATCHES])
        table.to_csv(HERE / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(table)} tasks, {int((pairs['class'] == cls).sum())} pairs")
    wide = pairs.pivot(index="instance_id", columns="pair", values="class").reindex(order)
    wide.columns = [c.replace(" × ", "_x_") for c in wide.columns]
    groups = pd.read_csv(HERE.parents[1] / "3_patches/tables/tasks_groups.csv").set_index("instance_id").groups
    wide = wide[["gold_x_mini", "gold_x_ami", "mini_x_ami"]].assign(identical_groups=groups)
    wide.rename_axis("task_id").to_csv(HERE / "all_tasks_by_classes.csv")
    print(f"all_tasks_by_classes.csv: {len(wide)} tasks")
    plot_groups(wide.identical_groups)


def plot_groups(groups: pd.Series) -> None:
    counts = groups.value_counts().sort_values()
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    ax.barh(counts.index, counts.values, color=["#cbd5e0" if g == "all different" else "#3182ce" for g in counts.index])
    for y, v in enumerate(counts.values):
        ax.text(v + 2, y, f"{v} ({v / counts.sum():.0%})", va="center", fontsize=8)
    ax.set_xlim(0, counts.max() * 1.18)
    ax.set_xlabel(f"tasks (of {counts.sum()})")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Which patches of a task are identical (exact or Type-1)", loc="left", fontsize=10)
    fig.savefig(HERE / "identical_groups.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
