"""Draws the sampling overview diagram of task_agent_sampling (figures/sampling_overview.png).

    python main_experiment/task_agent_sampling/make_overview.py      # from the repository root

Needs matplotlib.
"""
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
STEPS = [
    ("SWE-bench-Live lite", ["300 tasks"], None),
    ("Parts 1–2 · Tasks and agents",
     ["274 tasks whose gold patch passes on our server", "66 repositories",
      "Resolved: ami-agent 145, mini-SWE-agent 122"],
     "26 tasks removed: the gold patch fails on our server"),
    ("Part 3 · Patch identity",
     ["822 patch pairs: gold × mini, gold × ami and mini × ami for each task",
      "Static classes: exact, Type-1, same change in another place, Type-2, different, empty patch",
      "72 identical pairs (exact or Type-1)"], None),
    ("Part 4 · Outcome classes",
     ["Both agents pass: 92 tasks", "One agent passes: 83 tasks", "No agent passes: 99 tasks"], None),
    ("Part 4 · Filters",
     ["All three patches identical: 6 tasks", "Empty ami-agent patch: 9 tasks",
      "ami-agent failure caused by the environment: 2 tasks", "No Python file changed by the gold patch: 3 tasks"],
     None),
    ("Sampling pool · 254 tasks",
     ["Both pass: 84 tasks", "One passes: 78 tasks (mini 26, ami 52)", "None pass: 92 tasks"],
     "20 tasks removed by the filters"),
    ("Part 5 · Stratified sampling (seed 0)",
     ["Strata: 10 tasks per outcome class; in \"one passes\", 5 mini and 5 ami tasks",
      "Cells: fix scope (one or several functions) × benchmark tests (one or several FAIL_TO_PASS tests)",
      "Balanced allocation: the same mix of cells in every class",
      "Random order within each cell; at most one task per repository per class; no redraws"], None),
    ("Sample · 30 tasks, 90 patch pairs",
     ["8 identical pairs, kept as negative controls", "6 Type-2 pairs and 76 different pairs", "24 repositories"],
     None),
    ("Differential test generation", [], None),
]
WIDTH, MARGIN, PAD, LINE, GAP, WRAP = 6.8, 0.3, 0.14, 0.2, 0.42, 108


def main():
    boxes, y = [], 0.0
    for title, bullets, _ in STEPS:
        lines = [l for b in bullets for l in textwrap.wrap(b, WRAP, initial_indent="•  ", subsequent_indent="    ")]
        height = 2 * PAD + LINE * (1 + len(lines)) + (0.06 if lines else 0)
        boxes.append((y, height, title, lines))
        y += height + GAP
    total = y - GAP
    fig = plt.figure(figsize=(WIDTH + 2 * MARGIN, total + 2 * MARGIN))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-MARGIN, WIDTH + MARGIN)
    ax.set_ylim(total + MARGIN, -MARGIN)
    ax.axis("off")
    for i, (top, height, title, lines) in enumerate(boxes):
        last = i == len(boxes) - 1
        ax.add_patch(Rectangle((0, top), WIDTH, height, facecolor="#dbeafe" if last else "#f1f5f9",
                               edgecolor="#475569", linewidth=1))
        ax.text(WIDTH / 2, top + PAD + LINE / 2, title, ha="center", va="center", fontsize=10.5, fontweight="bold")
        for j, line in enumerate(lines):
            ax.text(PAD + 0.1, top + PAD + LINE * (j + 1.5) + 0.06, line, ha="left", va="center", fontsize=9)
        if i:
            prev_top, prev_height = boxes[i - 1][:2]
            ax.annotate("", xy=(WIDTH / 2, top), xytext=(WIDTH / 2, prev_top + prev_height),
                        arrowprops={"arrowstyle": "-|>", "color": "#475569", "lw": 1.2, "shrinkA": 0, "shrinkB": 0})
            note = STEPS[i][2]
            if note:
                ax.text(WIDTH / 2 + 0.12, top - GAP / 2, note, ha="left", va="center", fontsize=8.5,
                        style="italic", color="#475569")
    (HERE / "figures").mkdir(exist_ok=True)
    fig.savefig(HERE / "figures/sampling_overview.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
