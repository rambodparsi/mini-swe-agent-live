"""Draws the figures of Design.md.

    python main_experiment/differential_test_generation/PatchDiffTest/make_figures.py      # from the repository root

Visual vocabulary, the same in every figure:
    blue rectangle                 field of the SWE-bench-Live dataset
    blue document (folded corner)  input file given to the module (config, agents' predictions, prompt templates)
    white document                 artifact written by the module
    grey box                       stage of the pipeline
    coral rounded box              the LLM agent
    dashed box                     Docker container
"""
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"
INK, MUTED, EDGE = "#0f172a", "#475569", "#475569"
BLUE_FILL, BLUE_EDGE = "#dbeafe", "#1d4ed8"
STAGE_FILL, LLM_FILL, LLM_EDGE = "#e2e8f0", "#fde2d6", "#c2410c"
LINE = 0.2
STAGE_NAMES = ["1 · Prepare", "2 · Static check", "3 · Baseline runs", "4 · Generate", "5 · Validate"]


def figure(width: float, height: float):
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    return fig, ax


def wrap(text: str, width: int, bullet: bool = False) -> list[str]:
    if bullet:
        return textwrap.wrap(text, width, initial_indent="•  ", subsequent_indent="    ")
    return textwrap.wrap(text, width) or [""]


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops={"arrowstyle": "-|>", "color": EDGE, "lw": 1.1, "shrinkA": 0, "shrinkB": 0})


def shape(ax, kind: str, x, y, w, h):
    """Draws one element of the visual vocabulary."""
    if kind == "field":
        ax.add_patch(Rectangle((x, y), w, h, facecolor=BLUE_FILL, edgecolor=BLUE_EDGE, linewidth=1))
    elif kind in ("given", "doc"):
        fold = min(0.16, h / 2)
        given = kind == "given"
        ax.add_patch(Polygon([(x, y), (x + w - fold, y), (x + w, y + fold), (x + w, y + h), (x, y + h)], closed=True,
                             facecolor=BLUE_FILL if given else "white", edgecolor=BLUE_EDGE if given else EDGE,
                             linewidth=1))
        ax.add_patch(Polygon([(x + w - fold, y), (x + w - fold, y + fold), (x + w, y + fold)], closed=True,
                             facecolor=BLUE_EDGE if given else "#cbd5e1", edgecolor=BLUE_EDGE if given else EDGE,
                             linewidth=0.8))
    elif kind == "stage":
        ax.add_patch(Rectangle((x, y), w, h, facecolor=STAGE_FILL, edgecolor=EDGE, linewidth=1.1))
    elif kind == "llm":
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={min(0.12, h / 3)}",
                                    facecolor=LLM_FILL, edgecolor=LLM_EDGE, linewidth=1.1))
    elif kind == "container":
        ax.add_patch(Rectangle((x, y), w, h, facecolor="none", edgecolor=EDGE, linewidth=1.1,
                               linestyle=(0, (4, 3))))


def card(ax, kind, x, y, w, title, body, mono_title=False):
    """An element with a bold title and body lines; returns its height."""
    h = 0.22 + LINE * (1 + len(body))
    shape(ax, kind, x, y, w, h)
    ax.text(x + 0.12, y + 0.11 + LINE / 2, title, va="center", fontsize=9, fontweight="bold", color=INK,
            family="monospace" if mono_title else None)
    for i, line in enumerate(body):
        ax.text(x + 0.12, y + 0.11 + LINE * (i + 1.5), line, va="center", fontsize=8.5, color=INK)
    return h


def legend(ax, x, y):
    items = [("field", "Dataset field"), ("given", "Input file"), ("doc", "Artifact written by the module"),
             ("stage", "Stage"), ("llm", "LLM agent"), ("container", "Docker container")]
    for i, (kind, label) in enumerate(items):
        xx, yy = x + (i % 3) * 3.1, y + (i // 3) * 0.34
        shape(ax, kind, xx, yy, 0.34, 0.22)
        ax.text(xx + 0.45, yy + 0.11, label, va="center", fontsize=8.5, color=MUTED)


PIPELINE = [
    ("1 · Prepare", "Python", [("given", "config.yaml, agents' predictions"), ("field", "instance_id, patch, test_patch")],
     ["patches/", "pairs.csv"]),
    ("2 · Static check", "Python", [("doc", "patches/, pairs.csv")],
     ["static_pairs.csv", "changed_functions.csv"]),
    ("3 · Baseline runs", "Docker", [("doc", "patches/, pairs.csv"), ("doc", "static_pairs.csv, changed_functions.csv"),
                                    ("field", "docker_image, test_cmds, rebuild_cmds, log_parser"),
                                    ("field", "test_patch, FAIL_TO_PASS, PASS_TO_PASS (3a)")],
     ["benchmark.csv", "roles.csv", "targets.csv", "devsuite/", "developer_differences.csv",
                                    "benchmark_tests.csv"]),
    ("4 · Generate", "Docker + LLM", [("doc", "patches/, pairs.csv, targets.csv, devsuite/"),
                                     ("field", "docker_image, test_cmds, rebuild_cmds"),
                                     ("given", "prompt templates"), ("llm", "LLM agent")],
     ["generation/", "runs.csv"]),
    ("5 · Validate", "Docker", [("doc", "patches/, pairs.csv, roles.csv, targets.csv"), ("doc", "generation/"),
                                ("field", "docker_image, test_cmds, rebuild_cmds")],
     ["tests.csv", "coverage.csv", "pair_results.csv"]),
]


def pipeline():
    stage_h, gap, width, pitch = 0.66, 0.5, 11.2, 0.36
    heights = [max(stage_h, max(len(i), len(o)) * pitch) for _, _, i, o in PIPELINE]
    height = 0.6 + sum(heights) + gap * (len(PIPELINE) - 1) + 1.05
    fig, ax = figure(width, height)
    for x, label in ((2.1, "Reads"), (5.75, "Stage"), (9.15, "Writes")):
        ax.text(x, 0.28, label, ha="center", fontsize=9.5, style="italic", color=MUTED)
    y, prev = 0.6, None
    for (title, kind, ins, outs), h in zip(PIPELINE, heights):
        sy = y + (h - stage_h) / 2
        shape(ax, "stage", 4.45, sy, 2.6, stage_h)
        ax.text(5.75, sy + 0.24, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=INK)
        ax.text(5.75, sy + 0.46, kind, ha="center", va="center", fontsize=8.5, color=MUTED)
        if prev is not None:
            arrow(ax, 5.75, prev, 5.75, sy)
        prev = sy + stage_h
        for j, (k, label) in enumerate(ins):
            yy = y + h / 2 + (j - (len(ins) - 1) / 2) * pitch - 0.13
            shape(ax, k, 0.3, yy, 3.75, 0.26)
            ax.text(0.42, yy + 0.13, label, va="center", fontsize=8.5, color=INK)
            arrow(ax, 4.05, yy + 0.13, 4.45, sy + stage_h / 2)
        for j, label in enumerate(outs):
            yy = y + h / 2 + (j - (len(outs) - 1) / 2) * pitch - 0.13
            shape(ax, "doc", 7.45, yy, 2.9, 0.26)
            ax.text(7.57, yy + 0.13, label, va="center", fontsize=8.5, color=INK, family="monospace")
            arrow(ax, 7.05, sy + stage_h / 2, 7.45, yy + 0.13)
        y += h + gap
    legend(ax, 1.3, height - 0.85)
    fig.savefig(FIGURES / "F1_pipeline.png", dpi=200)
    plt.close(fig)


ARTIFACTS = [
    ("patches/", 0, [1, 2, 3, 4]), ("pairs.csv", 0, [1, 2, 3, 4]), ("static_pairs.csv", 1, [2]),
    ("changed_functions.csv", 1, [2]), ("benchmark.csv", 2, []), ("roles.csv", 2, [4]),
    ("targets.csv", 2, [3, 4]), ("devsuite/", 2, [3]), ("developer_differences.csv", 2, []),
    ("benchmark_tests.csv", 2, []),
    ("generation/", 3, [4]), ("runs.csv", 3, []),
    ("tests.csv", 4, []), ("coverage.csv", 4, []), ("pair_results.csv", 4, []),
]


def artifact_flow():
    row, x0, col = 0.36, 2.9, 1.35
    width = x0 + col * 5 + 0.3
    height = 1.3 + len(ARTIFACTS) * row + 0.55
    fig, ax = figure(width, height)
    for j, name in enumerate(STAGE_NAMES):
        ax.text(x0 + col * j + col / 2, 0.55, name.replace(" · ", "\n"), ha="center", va="center", fontsize=9,
                fontweight="bold", color=INK)
    for i, (name, writer, readers) in enumerate(ARTIFACTS):
        y = 1.1 + i * row
        if i % 2 == 0:
            ax.add_patch(Rectangle((0.2, y - row / 2), width - 0.4, row, facecolor="#f8fafc", edgecolor="none"))
        ax.text(0.3, y, name, va="center", fontsize=9, family="monospace", color=INK)
        xs = [x0 + col * j + col / 2 for j in (writer, *readers)]
        ax.plot([min(xs), max(xs)], [y, y], color="#94a3b8", lw=1, zorder=1)
        ax.scatter([xs[0]], [y], s=70, color=INK, zorder=2)
        ax.scatter(xs[1:], [y] * len(readers), s=70, facecolor="white", edgecolor=INK, linewidth=1.2, zorder=2)
    yl = height - 0.32
    ax.scatter([0.4], [yl], s=70, color=INK)
    ax.text(0.55, yl, "written by the stage", va="center", fontsize=8.5, color=MUTED)
    ax.scatter([2.6], [yl], s=70, facecolor="white", edgecolor=INK, linewidth=1.2)
    ax.text(2.75, yl, "read by the stage", va="center", fontsize=8.5, color=MUTED)
    ax.text(4.6, yl, "An artifact that no stage reads is a final output.", va="center", fontsize=8.5, color=MUTED)
    fig.savefig(FIGURES / "F2_artifact_flow.png", dpi=200)
    plt.close(fig)


STAGES = {
    "F3_prepare": (
        "1 · Prepare", "Python",
        [("given", "config.yaml", ["instance ids, prediction files, normalization per agent, seed"]),
         ("given", "Agents' predictions", ["one model patch per instance and agent"]),
         ("field", "Dataset", ["instance_id, patch, test_patch"])],
        ["Take the gold patch from the dataset and each agent's patch from its predictions",
         "Normalize agent patches as configured: repair hunks whose trailing context lines were stripped; drop "
         "changes to files that test_patch also changes",
         "Form the pairs gold × mini, gold × ami and mini × ami",
         "Draw, from the seed, which patch of each pair is Patch 1 and which is Patch 2"],
        [("patches/<instance_id>/<patch>.diff", ["<patch> is gold, mini or ami"]),
         ("pairs.csv", ["instance_id, pair, patch_1, patch_2"])]),
    "F4_static": (
        "2 · Static check", "Python",
        [("doc", "patches/, pairs.csv", ["from stage 1"])],
        ["Only code files are compared; test and documentation files are excluded",
         "Normalize the changed lines: drop comments and blank lines, join continuation lines, ignore whitespace "
         "outside string literals; keep the indentation of Python lines",
         "A pair is identical when both patches make the same normalized changes at the same places "
         "(Type-1 clone)",
         "List the functions each patch adds, modifies or deletes"],
        [("static_pairs.csv", ["instance_id, pair, identical"]),
         ("changed_functions.csv", ["instance_id, patch, file, function, change"])]),
    "F5_baseline": (
        "3 · Baseline runs", "Docker",
        [("doc", "patches/, pairs.csv", ["from stage 1"]),
         ("doc", "static_pairs.csv, changed_functions.csv", ["from stage 2"]),
         ("field", "Dataset", ["docker_image, test_cmds, rebuild_cmds, log_parser"]),
         ("field", "Dataset, 3a only", ["test_patch, FAIL_TO_PASS, PASS_TO_PASS"])],
        ["3a  Benchmark run: test_patch and one patch applied, FAIL_TO_PASS and PASS_TO_PASS run; the patch "
         "passes when all of them pass",
         "Pair role and outcome class follow from the identical pairs and from which patches pass",
         "3b  Developer suite: the repository's tests under base, Patch 1 and Patch 2, with call tracing and "
         "without test_patch",
         "Targets: the public entry points through which developer tests reach a function changed by either "
         "patch; at most 10, in rounds over the changed functions (at most 3 per function)",
         "Record developer tests whose outcome differs between Patch 1 and Patch 2, and benchmark tests that exist at "
         "the base commit"],
        [("benchmark.csv", ["instance_id, patch, passed, failed_tests"]),
         ("roles.csv", ["instance_id, pair, role, outcome_class"]),
         ("targets.csv", ["instance_id, pair, rank, file, function, patch, trace_length"]),
         ("devsuite/<instance_id>/", ["example tests and their shortest traces per target"]),
         ("developer_differences.csv", ["instance_id, pair, test, outcome_base, outcome_patch_1, outcome_patch_2"]),
         ("benchmark_tests.csv", ["instance_id, test, list, exists_at_base"])]),
    "F6_generate": (
        "4 · Generate", "Docker + LLM",
        [("doc", "patches/, pairs.csv", ["from stage 1"]),
         ("doc", "targets.csv, devsuite/", ["from stage 3"]),
         ("field", "Dataset", ["docker_image, test_cmds, rebuild_cmds"]),
         ("given", "Prompt templates", ["prompt adapted from PatchDiff, versioned"]),
         ("llm", "LLM agent", ["mini-SWE-agent with gpt-6.1-sol"])],
        ["The agent works in a container with the base commit, both patched copies and difftest (Figure 8)",
         "It receives the targets, both patches, example tests and traces",
         "It first writes an analysis of where the two patches differ",
         "It writes tests, runs them under base, Patch 1 and Patch 2 with difftest and revises them",
         "It ends with test_diff.py or NO_DIFFERENCE_FOUND, and a report for every target"],
        [("generation/<instance_id>/<pair>/", ["prompt.txt, analysis.md, test_diff.py, target_report.json, "
                                                "trajectory.json"]),
         ("runs.csv", ["instance_id, pair, verdict, steps, cost, seconds, prompt_version"])]),
    "F7_validate": (
        "5 · Validate", "Docker",
        [("doc", "generation/", ["the submitted test files and reports"]),
         ("doc", "patches/, pairs.csv", ["from stage 1"]),
         ("doc", "roles.csv, targets.csv", ["from stage 3"]),
         ("field", "Dataset", ["docker_image, test_cmds, rebuild_cmds"])],
        ["A new container: each test file runs 10 times under base, Patch 1 and Patch 2",
         "A test is stable when its 10 outcomes under a version are equal; it differs when it is stable under "
         "both patches with different outcomes",
         "Each differing test is checked against V1–V3 and marked if minor; each test is matched to the most similar developer test",
         "One traced run per patch records the targets each test reaches; each pair receives one result (Figure 9)"],
        [("tests.csv", ["instance_id, pair, test, outcomes per version, stable, differs, flags, marks, similar_developer_test"]),
         ("coverage.csv", ["instance_id, pair, target, reached"]),
         ("pair_results.csv", ["instance_id, pair, role, result, reason"])]),
}


def stage_figure(name: str):
    title, kind, inputs, steps, outputs = STAGES[name]
    in_w, mid_w, out_w, gap = 3.2, 4.1, 3.5, 0.5
    xs = [0.3, 0.3 + in_w + gap, 0.3 + in_w + mid_w + 2 * gap]
    width = xs[2] + out_w + 0.3
    step_lines = [l for s in steps for l in wrap(s, 56, bullet=True)]
    mid_h = 0.66 + LINE * len(step_lines) + 0.12
    in_body = [[l for b in body for l in wrap(b, 40)] for _, _, body in inputs]
    out_body = [[l for b in body for l in wrap(b, 44)] for _, body in outputs]
    hs = lambda bodies: [0.22 + LINE * (1 + len(b)) for b in bodies]
    total = lambda h: sum(h) + 0.2 * (len(h) - 1)
    height = 0.6 + max(total(hs(in_body)), total(hs(out_body)), mid_h) + 0.35
    fig, ax = figure(width, height)
    for x, w, label in ((xs[0], in_w, "Reads"), (xs[1], mid_w, "What happens"), (xs[2], out_w, "Writes")):
        ax.text(x + w / 2, 0.3, label, ha="center", fontsize=9.5, style="italic", color=MUTED)
    top, span = 0.6, height - 0.95
    mid_y = top + (span - mid_h) / 2
    shape(ax, "stage", xs[1], mid_y, mid_w, mid_h)
    ax.text(xs[1] + mid_w / 2, mid_y + 0.22, title, ha="center", va="center", fontsize=10.5, fontweight="bold",
            color=INK)
    ax.text(xs[1] + mid_w / 2, mid_y + 0.44, kind, ha="center", va="center", fontsize=8.5, color=MUTED)
    for i, line in enumerate(step_lines):
        ax.text(xs[1] + 0.15, mid_y + 0.72 + LINE * i, line, va="center", fontsize=8.5, color=INK)
    y = top + (span - total(hs(in_body))) / 2
    for (k, t, _), body in zip(inputs, in_body):
        h = card(ax, k, xs[0], y, in_w, t, body)
        arrow(ax, xs[0] + in_w, y + h / 2, xs[1], mid_y + mid_h / 2)
        y += h + 0.2
    y = top + (span - total(hs(out_body))) / 2
    for (t, _), body in zip(outputs, out_body):
        h = card(ax, "doc", xs[2], y, out_w, t, body, mono_title=True)
        arrow(ax, xs[1] + mid_w, mid_y + mid_h / 2, xs[2], y + h / 2)
        y += h + 0.2
    fig.savefig(FIGURES / f"{name}.png", dpi=200)
    plt.close(fig)


def generation_container():
    fig, ax = figure(10.8, 5.3)
    shape(ax, "container", 0.3, 0.3, 6.7, 4.3)
    ax.text(0.45, 0.5, "Docker container of one pair (stage 4)", va="center", fontsize=9, style="italic",
            color=MUTED)
    folders = [("/testbed", "base commit, not to be modified"), ("/patch1", "Patch 1 applied, for reading"),
               ("/patch2", "Patch 2 applied, for reading"), ("/work", "analysis, tests, target report")]
    for i, (t, body) in enumerate(folders):
        x, y = 0.6 + (i % 2) * 3.15, 0.8 + (i // 2) * 1.0
        ax.add_patch(Rectangle((x, y), 2.9, 0.78, facecolor="white", edgecolor=EDGE))
        ax.text(x + 0.14, y + 0.25, t, fontsize=9.5, fontweight="bold", family="monospace", va="center", color=INK)
        ax.text(x + 0.14, y + 0.54, body, fontsize=8.5, va="center", color=INK)
    shape(ax, "stage", 0.6, 2.9, 6.05, 1.45)
    ax.text(0.75, 3.15, "difftest [FILE]", fontsize=9.5, fontweight="bold", family="monospace", va="center",
            color=INK)
    for i, line in enumerate(["runs FILE with the task's test command in fresh copies of base, Patch 1",
                              "and Patch 2, and shows each test's outcome under the three versions",
                              "together with warnings for the validity rules V1–V3"]):
        ax.text(0.75, 3.5 + LINE * i, line, fontsize=8.5, va="center", color=INK)
    shape(ax, "llm", 7.6, 0.85, 2.9, 0.8)
    ax.text(9.05, 1.1, "LLM agent", ha="center", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.text(9.05, 1.38, "mini-SWE-agent, gpt-6.1-sol", ha="center", va="center", fontsize=8.5, color=MUTED)
    arrow(ax, 7.6, 1.1, 7.0, 1.1)
    arrow(ax, 7.0, 1.42, 7.6, 1.42)
    ax.add_patch(Rectangle((7.6, 2.2), 2.9, 2.75, facecolor="#fef2f2", edgecolor="#b91c1c", linestyle=(0, (4, 3))))
    ax.text(7.75, 2.45, "Not given to the agent", fontsize=9.5, fontweight="bold", va="center", color="#7f1d1d")
    for i, line in enumerate(["test_patch", "FAIL_TO_PASS, PASS_TO_PASS", "problem_statement (issue text)",
                              "which patch is gold", "which patch passes", "which developer tests differ",
                              "git history after the base commit"]):
        ax.text(7.75, 2.8 + 0.3 * i, "×  " + line, fontsize=8.5, va="center", color="#7f1d1d")
    fig.savefig(FIGURES / "F8_generation_container.png", dpi=200)
    plt.close(fig)


def pair_result():
    fig, ax = figure(10.4, 5.1)
    checks = [("Did the agent report NO_DIFFERENCE_FOUND, or submit\na test file that runs under at least one patch?", "error"),
              ("Is there a stable test whose outcome differs\nbetween Patch 1 and Patch 2?", "no difference"),
              ("Does at least one of these tests\nfollow the validity rules V1–V3?", "flagged difference only")]
    y = 0.35
    for i, (question, result) in enumerate(checks):
        shape(ax, "stage", 0.4, y, 4.8, 0.85)
        ax.text(2.8, y + 0.425, question, ha="center", va="center", fontsize=9, color=INK)
        ax.add_patch(Rectangle((6.5, y + 0.15), 3.5, 0.55, facecolor="white", edgecolor=INK, linewidth=1.4))
        ax.text(8.25, y + 0.425, result, ha="center", va="center", fontsize=9.5, fontweight="bold", color=INK)
        arrow(ax, 5.2, y + 0.425, 6.5, y + 0.425)
        ax.text(5.85, y + 0.3, "no", ha="center", fontsize=8.5, color=MUTED)
        arrow(ax, 2.8, y + 0.85, 2.8, y + 1.25)
        ax.text(2.95, y + 1.05, "yes", va="center", fontsize=8.5, color=MUTED)
        y += 1.25
    ax.add_patch(Rectangle((1.05, y), 3.5, 0.55, facecolor="white", edgecolor=INK, linewidth=1.4))
    ax.text(2.8, y + 0.275, "valid difference", ha="center", va="center", fontsize=9.5, fontweight="bold",
            color=INK)
    fig.savefig(FIGURES / "F9_pair_result.png", dpi=200)
    plt.close(fig)


def main():
    FIGURES.mkdir(exist_ok=True)
    for old in FIGURES.glob("*.png"):
        old.unlink()
    pipeline()
    artifact_flow()
    for name in STAGES:
        stage_figure(name)
    generation_container()
    pair_result()
    print(f"figures: {FIGURES}")


if __name__ == "__main__":
    main()
