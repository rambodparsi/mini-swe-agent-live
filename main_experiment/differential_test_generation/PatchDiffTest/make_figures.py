"""Draws the figures of Design.md: the PatchDiffTest pipeline and one diagram per stage.

    python main_experiment/differential_test_generation/PatchDiffTest/make_figures.py      # from the repository root

Needs matplotlib. Writes figures/*.png next to this script.
"""
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"
EDGE, TEXT, MUTED = "#475569", "#0f172a", "#475569"
FILL = {"python": "#f1f5f9", "docker": "#e0f2f1", "llm": "#fde8e1", "data": "#ffffff"}
LINE = 0.2

STAGES = [
    ("1 · Prepare", "python", ["Config file", "Dataset", "Agents' predictions"],
     ["Three patches per task", "Three pairs per task", "Patch 1 / Patch 2 order"]),
    ("2 · Static check", "python", ["Patches", "Pairs"],
     ["Identical pairs (negative controls)", "Changed functions per patch"]),
    ("3 · Baseline runs", "docker", ["Patches, changed functions", "Docker images", "Test patch, test lists"],
     ["Pass/fail per patch", "Pair roles, positive controls", "Targets, example tests, traces"]),
    ("4 · Generate", "llm", ["Pair, targets, examples", "Prompt templates", "LLM"],
     ["Test file or no-difference reason", "Trajectory, cost, steps"]),
    ("5 · Validate", "docker", ["Submitted test files", "Base, Patch 1, Patch 2"],
     ["Test outcomes, flags, target coverage", "One result per pair"]),
]

DETAILS = {
    "1_prepare": ("1 · Prepare", "python",
                  [("Config file", "task ids, prediction files, settings, seed"),
                   ("Dataset", "instance_id, repo, patch (gold), test_patch"),
                   ("Agents' predictions", "one model patch per task and agent")],
                  ["Take gold from the dataset and each agent's patch from its predictions",
                   "Normalize agent patches if configured: repair stripped context, drop changes to files the "
                   "test patch also changes",
                   "Form the pairs gold × mini, gold × ami, mini × ami",
                   "Draw once per pair, from the seed, which patch is Patch 1 and which Patch 2"],
                  [("patches/<task>/<patch>.diff", "one file per task and patch"),
                   ("pairs.csv", "task, pair, patch_1, patch_2"),
                   ("record.json", "config, commit, time")]),
    "2_static": ("2 · Static check", "python",
                 [("patches/", "from stage 1"), ("pairs.csv", "from stage 1")],
                 ["Compare the code of each pair after removing comments, whitespace and line breaks; "
                  "Python indentation is kept (Type-1 clone check)",
                  "Mark identical pairs as negative controls",
                  "List the functions each patch adds, changes or removes"],
                 [("static_pairs.csv", "task, pair, identical"),
                  ("changed_functions.csv", "task, patch, file, function, change")]),
    "3_baseline": ("3 · Baseline runs", "docker",
                   [("patches/, changed_functions.csv", "from stages 1–2"),
                    ("Dataset", "docker_image, test_cmds, rebuild_cmds, log_parser"),
                    ("Dataset (3a only)", "test_patch, FAIL_TO_PASS, PASS_TO_PASS")],
                   ["3a Benchmark run: apply the test patch and each patch, run FAIL_TO_PASS and PASS_TO_PASS; "
                    "pass = all of them pass",
                    "Assign pair roles: negative control, pass × pass, pass × fail, fail × fail",
                    "3b Developer suite under base, Patch 1 and Patch 2 with call tracing, without the test patch",
                    "Targets: public entry points through which tests reach any changed function of either patch, "
                    "ranked by trace length, at most 10"],
                   [("benchmark.csv", "task, patch, pass, failing tests"),
                    ("roles.csv", "task, pair, role, outcome class"),
                    ("targets.csv", "task, pair, rank, target, patch, trace length"),
                    ("devsuite/<task>/", "example tests, traces, differing tests")]),
    "4_generate": ("4 · Generate", "llm",
                   [("pairs.csv, patches/", "from stage 1"),
                    ("targets.csv, devsuite/", "from stage 3"),
                    ("Prompt templates", "PatchDiff's prompts + our rules"),
                    ("LLM", "openai/gpt-6.1-sol")],
                   ["Container: base commit, /patch1, /patch2, /work and the difftest command; no test patch",
                    "mini-SWE-agent gets the targets, both patches, example tests and traces",
                    "It writes tests, runs them under both patches with difftest and revises them",
                    "It finishes with /work/test_diff.py or NO_DIFFERENCE_FOUND and a reason"],
                   [("<task>/<pair>/test_diff.py", "the submitted tests"),
                    ("<task>/<pair>/trajectory.json", "every step of the agent"),
                    ("runs.csv", "verdict, cost, steps, time, prompt version")]),
    "5_validate": ("5 · Validate", "docker",
                   [("test_diff.py", "from stage 4"), ("Patches", "from stage 1"),
                    ("Dataset", "docker_image, test_cmds")],
                   ["Fresh containers; each test file runs 5 times under base, Patch 1 and Patch 2",
                    "Stable test: the same outcome in all 5 runs; differing test: stable under both patches with "
                    "different outcomes",
                    "Static validity check of each test: private state, patching project code, reading source files",
                    "Trace which targets each test reaches; give each pair one result"],
                   [("tests.csv", "task, pair, test, outcomes, stable, flags, targets"),
                    ("pair_results.csv", "valid difference, flagged only, no difference, error"),
                    ("coverage.csv", "targets tested per pair")]),
}


def wrap(text: str, width: int) -> list[str]:
    return textwrap.wrap(text, width)


def box(ax, x, y, w, h, kind, title=None, lines=(), center_lines=False):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=FILL[kind], edgecolor=EDGE, linewidth=1))
    top = y + 0.16
    if title:
        ax.text(x + w / 2, top + LINE / 2, title, ha="center", va="center", fontsize=10, fontweight="bold",
                color=TEXT)
        top += LINE + 0.06
    for i, line in enumerate(lines):
        ax.text(x + w / 2 if center_lines else x + 0.14, top + LINE * (i + 0.5), line,
                ha="center" if center_lines else "left", va="center", fontsize=8.5, color=TEXT)


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops={"arrowstyle": "-|>", "color": EDGE, "lw": 1.1, "shrinkA": 0, "shrinkB": 0})


def legend(ax, x, y):
    for i, (kind, label) in enumerate([("python", "Python only"), ("docker", "Docker"),
                                       ("llm", "Docker and LLM"), ("data", "Inputs and outputs")]):
        ax.add_patch(Rectangle((x + i * 1.9, y), 0.18, 0.18, facecolor=FILL[kind], edgecolor=EDGE, linewidth=0.8))
        ax.text(x + i * 1.9 + 0.26, y + 0.09, label, va="center", fontsize=8.5, color=MUTED)


def figure(width, height):
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    return fig, ax


def pipeline():
    side_h, stage_h, gap = 0.36, 0.62, 0.42
    height = 0.4 + len(STAGES) * (stage_h + gap) + 0.3
    fig, ax = figure(9.6, height)
    for i, (title, kind, inputs, outputs) in enumerate(STAGES):
        y = 0.3 + i * (stage_h + gap)
        box(ax, 3.4, y, 2.8, stage_h, kind, title=title)
        if i:
            arrow(ax, 4.8, y - gap, 4.8, y)
        for j, label in enumerate(inputs):
            yy = y + stage_h / 2 + (j - (len(inputs) - 1) / 2) * (side_h - 0.12) - 0.12
            ax.text(3.2, yy + 0.12, label, ha="right", va="center", fontsize=8.5, color=TEXT)
        arrow(ax, 3.25, y + stage_h / 2, 3.4, y + stage_h / 2)
        for j, label in enumerate(outputs):
            yy = y + stage_h / 2 + (j - (len(outputs) - 1) / 2) * (side_h - 0.12) - 0.12
            ax.text(6.55, yy + 0.12, label, ha="left", va="center", fontsize=8.5, color=TEXT)
        arrow(ax, 6.2, y + stage_h / 2, 6.45, y + stage_h / 2)
    ax.text(1.6, 0.14, "Inputs", ha="center", fontsize=9, color=MUTED, style="italic")
    ax.text(4.8, 0.14, "Stage", ha="center", fontsize=9, color=MUTED, style="italic")
    ax.text(7.9, 0.14, "Outputs", ha="center", fontsize=9, color=MUTED, style="italic")
    legend(ax, 1.4, height - 0.32)
    fig.savefig(FIGURES / "F0_pipeline.png", dpi=200)
    plt.close(fig)


def stage(name: str):
    title, kind, inputs, steps, outputs = DETAILS[name]
    width = 11.0
    in_w, mid_w, out_w, gap = 2.9, 3.9, 2.9, 0.45
    xs = [0.25, 0.25 + in_w + gap, 0.25 + in_w + mid_w + 2 * gap]
    step_lines = [l for s in steps for l in textwrap.wrap(s, 56, initial_indent="•  ", subsequent_indent="    ")]
    side_h = lambda item: 0.24 + LINE * (1 + len(wrap(item[1], 40)))
    in_total = sum(side_h(i) for i in inputs) + 0.18 * (len(inputs) - 1)
    out_total = sum(side_h(o) for o in outputs) + 0.18 * (len(outputs) - 1)
    mid_h = 0.38 + LINE * (1 + len(step_lines)) + 0.06
    height = max(in_total, out_total, mid_h) + 0.9
    fig, ax = figure(width, height)
    mid_y = (height - mid_h) / 2
    box(ax, xs[1], mid_y, mid_w, mid_h, kind, title=title, lines=step_lines)
    for col, items, x in ((0, inputs, xs[0]), (2, outputs, xs[2])):
        total = in_total if col == 0 else out_total
        y = (height - total) / 2
        for item in items:
            h = side_h(item)
            box(ax, x, y, in_w, h, "data", title=None, lines=[item[0], *wrap(item[1], 40)])
            ax.texts[-1 - len(wrap(item[1], 40))].set_fontweight("bold")
            if col == 0:
                arrow(ax, x + in_w, y + h / 2, xs[1], mid_y + mid_h / 2)
            else:
                arrow(ax, xs[1] + mid_w, mid_y + mid_h / 2, x, y + h / 2)
            y += h + 0.18
    ax.text(xs[0] + in_w / 2, 0.22, "Inputs", ha="center", fontsize=9, color=MUTED, style="italic")
    ax.text(xs[1] + mid_w / 2, 0.22, "What happens", ha="center", fontsize=9, color=MUTED, style="italic")
    ax.text(xs[2] + out_w / 2, 0.22, "Outputs", ha="center", fontsize=9, color=MUTED, style="italic")
    fig.savefig(FIGURES / f"F{name}.png", dpi=200)
    plt.close(fig)


def main():
    FIGURES.mkdir(exist_ok=True)
    pipeline()
    for name in DETAILS:
        stage(name)
    print(f"figures: {FIGURES}")


if __name__ == "__main__":
    main()
