"""Part 5: stratified, balanced sample of 30 tasks for differential test generation (see README.md).

Strata: both pass (10), one passes split into only mini (5) and only ami (5), none pass (10). Inside each, four cells
from fix scope (gold patch changes one function / several) and benchmark test strength (one FAIL_TO_PASS test /
several), with the same mix in every class. A random order per cell (one seed) and one task per repository per class.

    python main_experiment/task_agent_sampling/5_sampling/sample_tasks.py [--seed 0]      # from the repository root
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import typer  # noqa: E402

HERE = Path(__file__).resolve().parent
PARTS = HERE.parent
TABLES, FIGURES = HERE / "tables", HERE / "figures"
STRATA = ["both pass", "one passes: mini", "one passes: ami", "none pass"]
CLASSES = {"both pass": "both pass", "one passes: mini": "one passes", "one passes: ami": "one passes",
           "none pass": "none pass"}
CELLS = [("one function", "one test"), ("one function", "several tests"), ("several functions", "one test"),
         ("several functions", "several tests")]
TARGETS = {"both pass": [3, 2, 2, 3], "one passes: mini": [2, 1, 1, 1], "one passes: ami": [1, 1, 1, 2],
           "none pass": [3, 2, 2, 3]}
FALLBACK = {0: [1, 2, 3], 1: [0, 3, 2], 2: [3, 0, 1], 3: [2, 1, 0]}
CELL_NAMES = [f"{s}, {t}" for s, t in CELLS]


def load() -> pd.DataFrame:
    tasks = pd.read_csv(PARTS / "4_samples/sample_selection_process/filtered_tasks.csv")
    features = pd.read_csv(PARTS / "2_agents/tables/tasks_agents.csv").rename(columns={"instance_id": "task_id"})
    t = tasks.merge(features[["task_id", "gold_functions", "f2p_tests"]], on="task_id", validate="1:1")
    t["stratum"] = np.where(t.outcome_class == "one passes", "one passes: " + t.passing_agent.fillna(""),
                            t.outcome_class)
    t["fix_scope"] = np.where(t.gold_functions <= 1, "one function", "several functions")
    t["test_strength"] = np.where(t.f2p_tests <= 1, "one test", "several tests")
    t["cell"] = t.fix_scope + ", " + t.test_strength
    return t


def draw(pool: pd.DataFrame, seed: int) -> tuple[pd.DataFrame, list[dict]]:
    rng = np.random.default_rng(seed)
    order = {i: rng.permutation(len(g)) for i, g in pool.groupby(["stratum", "cell"]).groups.items()}
    picked, moves = [], []
    for cls in dict.fromkeys(CLASSES.values()):
        used_repos, used_ids = set(), set()
        strata = [s for s in STRATA if CLASSES[s] == cls]
        cells = [(s, c) for s in strata for c in range(4)]
        cells.sort(key=lambda sc: len(pool[(pool.stratum == sc[0]) & (pool.cell == CELL_NAMES[sc[1]])]))

        def take(stratum: str, cell: int, n: int) -> int:
            group = pool[(pool.stratum == stratum) & (pool.cell == CELL_NAMES[cell])]
            got = 0
            for i in order.get((stratum, CELL_NAMES[cell]), []):
                row = group.iloc[i]
                if got == n:
                    break
                if row.repo in used_repos or row.task_id in used_ids:
                    continue
                used_repos.add(row.repo)
                used_ids.add(row.task_id)
                picked.append(row.to_dict())
                got += 1
            return got

        for stratum, cell in cells:
            target = TARGETS[stratum][cell]
            got = take(stratum, cell, target)
            for other in FALLBACK[cell]:
                if got >= target:
                    break
                moved = take(stratum, other, target - got)
                if moved:
                    moves.append({"stratum": stratum, "short_cell": CELL_NAMES[cell], "taken_from": CELL_NAMES[other],
                                  "tasks": moved})
                got += moved
            if got < target:
                raise RuntimeError(f"{stratum}: only {got} of {target} tasks for {CELL_NAMES[cell]}")
    sample = pd.DataFrame(picked)
    sizes = pool.groupby(["stratum", "cell"]).size()
    counts = sample.groupby(["stratum", "cell"]).size()
    sample["weight"] = [round(sizes[(s, c)] / counts[(s, c)], 2) for s, c in zip(sample.stratum, sample.cell)]
    sample["stratum"] = pd.Categorical(sample.stratum, STRATA)
    sample["cell"] = pd.Categorical(sample.cell, CELL_NAMES)
    return sample.sort_values(["stratum", "cell", "task_id"]).reset_index(drop=True), moves


def tables(pool: pd.DataFrame, sample: pd.DataFrame, moves: list[dict], seed: int) -> None:
    TABLES.mkdir(exist_ok=True)
    cells = pd.crosstab(pool.stratum, pool.cell).reindex(index=STRATA, columns=CELL_NAMES, fill_value=0)
    cells["all"] = cells.sum(axis=1)
    cells.to_csv(TABLES / "T1_pool_cells.csv")

    rows = []
    for s in STRATA:
        for i, c in enumerate(CELL_NAMES):
            moved_in = sum(m["tasks"] for m in moves if m["stratum"] == s and m["taken_from"] == c)
            rows.append({"stratum": s, "cell": c, "pool": int(cells.loc[s, c]), "target": TARGETS[s][i],
                         "sampled": int(((sample.stratum == s) & (sample.cell == c)).sum()),
                         "taken for a short cell": moved_in})
    pd.DataFrame(rows).to_csv(TABLES / "T2_allocation.csv", index=False)
    pd.DataFrame(moves, columns=["stratum", "short_cell", "taken_from", "tasks"]).to_csv(
        TABLES / "T2b_moves.csv", index=False)

    rows = []
    for s in STRATA:
        for name, d in (("pool", pool[pool.stratum == s]), ("sample", sample[sample.stratum == s])):
            rows.append({"stratum": s, "set": name, "tasks": len(d),
                         "gold lines changed, median": d.gold_lines_changed.median(),
                         "gold lines changed, min": d.gold_lines_changed.min(),
                         "gold lines changed, max": d.gold_lines_changed.max(),
                         "gold functions, median": d.gold_functions.median(),
                         "FAIL_TO_PASS tests, median": d.f2p_tests.median(),
                         "one function, %": round(100 * (d.fix_scope == "one function").mean()),
                         "one test, %": round(100 * (d.test_strength == "one test").mean()),
                         "repositories": d.repo.nunique(), "seed": seed})
    pd.DataFrame(rows).to_csv(TABLES / "T3_sample_vs_pool.csv", index=False)


def figures(pool: pd.DataFrame, sample: pd.DataFrame) -> None:
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9})
    fig, axes = plt.subplots(1, 4, figsize=(11, 2.6), sharey=True)
    for ax, s in zip(axes, STRATA):
        p = pool[pool.stratum == s].cell.value_counts().reindex(CELL_NAMES, fill_value=0)
        q = sample[sample.stratum == s].cell.value_counts().reindex(CELL_NAMES, fill_value=0)
        y = np.arange(4)
        ax.barh(y, p.values, color="#e2e8f0", label="pool")
        ax.barh(y, q.values, color="#3182ce", label="sample")
        for i, (a, b) in enumerate(zip(p.values, q.values)):
            ax.text(a + 0.5, i, f"{b} of {a}", va="center", fontsize=7.5)
        ax.set_yticks(y, CELL_NAMES)
        ax.set_xlim(0, p.max() * 1.45)
        ax.set_title(f"{s} ({q.sum()} of {p.sum()})", loc="left", fontsize=9)
        ax.set_xlabel("tasks")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].invert_yaxis()
    fig.suptitle("F1. Tasks per cell: pool and sample", x=0.02, ha="left", fontsize=10)
    fig.tight_layout()
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 0.0))
    fig.savefig(FIGURES / "F1_cells.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    rng = np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(7, 2.8))
    for i, s in enumerate(STRATA):
        p = pool[pool.stratum == s]
        jitter = i + rng.uniform(-0.18, 0.18, len(p))
        chosen = p.task_id.isin(sample.task_id)
        ax.scatter(p.gold_lines_changed[~chosen], jitter[~chosen], s=10, color="#cbd5e0", label="pool" if i == 0 else None)
        ax.scatter(p.gold_lines_changed[chosen], jitter[chosen], s=28, color="#3182ce", edgecolor="white",
                   linewidth=0.5, label="sampled" if i == 0 else None)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_yticks(range(4), STRATA)
    ax.invert_yaxis()
    ax.set_xlabel("gold lines changed (log scale)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.45, -0.25))
    ax.set_title("F2. Size of the gold fix: every pool task, sampled tasks in blue", loc="left", fontsize=10)
    fig.savefig(FIGURES / "F2_fix_size.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main(seed: int = typer.Option(0, help="Seed of the random order inside each cell.")):
    pool = load()
    sample, moves = draw(pool, seed)
    columns = ["task_id", "outcome_class", "passing_agent", "stratum", "cell", "fix_scope", "test_strength", "repo",
               "gold_functions", "f2p_tests", "gold_lines_changed", "gold_x_mini", "gold_x_ami", "mini_x_ami",
               "identical_groups", "weight"]
    sample[columns].to_csv(HERE / "sample.csv", index=False)
    (HERE / "sample_instances.txt").write_text("\n".join(sample.task_id) + "\n")
    tables(pool, sample, moves, seed)
    figures(pool, sample)
    print(sample[["stratum", "cell", "task_id", "repo"]].to_string(index=False))
    print(f"moves: {moves or 'none'}\nseed: {seed}")


if __name__ == "__main__":
    typer.run(main)
