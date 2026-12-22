"""Part 4, sample selection: the tasks left for sampling after the filters.

Filters, applied in this order to the 274 tasks of all_tasks_by_outcome.csv:

    1. all three patches identical   drop tasks where gold, mini and ami are identical (exact or Type-1);
                                     tasks where only two of them are identical stay
    2. empty patch                   drop tasks where ami-agent's patch is empty
    3. environment failure           drop tasks where ami-agent's evaluation failed for a reason that is not a wrong
                                     fix (no tests ran, or the patch did not apply); mini-SWE-agent's evaluation has
                                     no such errors
    4. no Python change              drop tasks whose gold patch changes no .py file

It writes:

    filtered_tasks.csv          the tasks left, with their outcome class and the columns of all_tasks_by_outcome.csv
    tables/T8_filters.csv       tasks left after each filter, per outcome class
    figures/F6_filters.png      the same as a plot

    python main_experiment/task_agent_sampling/4_samples/sample_selection_process/filter_tasks.py

Run from the repository root, after build_outcome_classes.py. Needs 2_agents/tables/tasks_agents.csv, pandas and
matplotlib.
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
PAIRS = ["gold_x_mini", "gold_x_ami", "mini_x_ami"]
ENVIRONMENT_FAILURES = {"no_tests_ran", "patch_rejected_hunks"}
FILTERS = {
    "all three patches identical": lambda t: t.identical_groups == "{gold, mini, ami}",
    "empty patch": lambda t: t[PAIRS].eq("empty patch").any(axis=1),
    "environment failure": lambda t: t.ami_reason.isin(ENVIRONMENT_FAILURES),
    "no Python change": lambda t: t.gold_source_files == 0,
}


def counts(t: pd.DataFrame, step: str) -> dict:
    one = t[t.outcome_class == "one passes"]
    return {"step": step, **{c: int((t.outcome_class == c).sum()) for c in OUTCOMES},
            "one passes: mini": int((one.passing_agent == "mini").sum()),
            "one passes: ami": int((one.passing_agent == "ami").sum()), "all": len(t)}


def main():
    tasks = pd.read_csv(HERE / "all_tasks_by_outcome.csv")
    reasons = pd.read_csv(PARTS / "2_agents/tables/tasks_agents.csv").set_index("instance_id").ami_reason
    tasks["ami_reason"] = tasks.task_id.map(reasons)
    steps = [counts(tasks, "all gold-passing tasks")]
    for name, drop in FILTERS.items():
        tasks = tasks[~drop(tasks)]
        steps.append(counts(tasks, f"without {name}"))
    tasks.to_csv(HERE / "filtered_tasks.csv", index=False)
    TABLES.mkdir(exist_ok=True)
    table = pd.DataFrame(steps)
    table.to_csv(TABLES / "T8_filters.csv", index=False)
    print(table.to_string(index=False))

    FIGURES.mkdir(exist_ok=True)
    first, last = table.iloc[0], table.iloc[-1]
    fig, ax = plt.subplots(figsize=(6.5, 2.2))
    y = range(len(OUTCOMES))
    ax.barh(y, [first[c] for c in OUTCOMES], color="#e2e8f0", label="before the filters")
    ax.barh(y, [last[c] for c in OUTCOMES], color="#3182ce", label="left for sampling")
    for i, c in enumerate(OUTCOMES):
        ax.text(last[c] / 2, i, str(last[c]), ha="center", va="center", color="white", fontsize=8)
        ax.text(first[c] + 1, i, f"of {first[c]}", va="center", fontsize=8)
    ax.set_yticks(list(y), OUTCOMES)
    ax.invert_yaxis()
    ax.set_xlim(0, max(first[c] for c in OUTCOMES) * 1.15)
    ax.set_xlabel("tasks")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.45, -0.35))
    ax.set_title("F6. Tasks left for sampling after the filters, per outcome class", loc="left", fontsize=10)
    fig.savefig(FIGURES / "F6_filters.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
