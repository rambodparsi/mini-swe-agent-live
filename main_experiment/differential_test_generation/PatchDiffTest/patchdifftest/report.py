"""Report of one run: SUMMARY.md and figures/ in the run folder, from its CSVs, run.json and timing.csv only."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from patchdifftest.common import Config, read_csv  # noqa: E402

ROLES = ["negative control", "pass × fail", "pass × pass", "fail × fail"]
RESULTS = ["valid difference", "flagged difference only", "no difference", "error"]
COLORS = {"valid difference": "#2b6cb0", "flagged difference only": "#d69e2e", "no difference": "#a0aec0",
          "error": "#c53030"}  # fmt: skip
HATCHES = {"valid difference": "", "flagged difference only": "//", "no difference": "..", "error": "xx"}
STAGES = {"1": "Prepare", "2": "Static check", "3": "Baseline runs", "4": "Generate", "5": "Validate"}
SIZES = {"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8, "xtick.labelsize": 7,
         "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
         "savefig.dpi": 300, "savefig.bbox": "tight"}  # fmt: skip


def hours(seconds: float) -> str:
    return f"{seconds / 3600:.1f} h" if seconds >= 3600 else f"{seconds / 60:.1f} min"


def table(header: list[str], rows: list[list]) -> str:
    cell = lambda v: str(v).replace("|", "\\|")  # noqa: E731
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] +
                     ["| " + " | ".join(map(cell, r)) + " |" for r in rows]) + "\n"  # fmt: skip


def results_figure(results: list[dict], path: Path):
    """Pair results by role: one horizontal stacked bar per role."""
    counts = {role: Counter(r["result"] for r in results if r["role"] == role) for role in ROLES}
    roles = [r for r in ROLES if counts[r]]
    with plt.rc_context(SIZES):
        fig, ax = plt.subplots(figsize=(6, 0.5 + 0.45 * len(roles)))
        left = [0] * len(roles)
        for result in RESULTS:
            values = [counts[r][result] for r in roles]
            if not any(values):
                continue
            bars = ax.barh(roles, values, left=left, color=COLORS[result], hatch=HATCHES[result], edgecolor="white",
                           linewidth=0.6, label=result)  # fmt: skip
            for bar, v in zip(bars, values):
                if v:
                    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_y() + bar.get_height() / 2, str(v), ha="center",
                            va="center", fontsize=7, color="white" if result in ("valid difference", "error") else "black")  # fmt: skip
            left = [a + b for a, b in zip(left, values)]
        ax.invert_yaxis()
        ax.set_xlabel("Pairs")
        ax.set_title(f"Pair results by role ({len(results)} pairs)", loc="left")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32 - 0.05 * (4 - len(roles))), ncols=4)
        fig.savefig(path)
    return fig


def time_figure(timing: list[dict], path: Path):
    """Container time per task, summed over its jobs, stacked by stage 3, 4 and 5; tasks sorted by total."""
    per = defaultdict(Counter)
    for t in timing:
        if t["seconds"] and t["status"] != "reused":
            per[t["instance_id"]][t["stage"]] += float(t["seconds"]) / 3600
    tasks = sorted(per, key=lambda i: sum(per[i].values()))
    with plt.rc_context(SIZES):
        fig, ax = plt.subplots(figsize=(6, 0.6 + 0.16 * len(tasks)))
        left = [0.0] * len(tasks)
        for stage, color, hatch in (("3", "#4a5568", ""), ("4", "#2b6cb0", "//"), ("5", "#a0aec0", "..")):
            values = [per[i][stage] for i in tasks]
            if any(values):
                ax.barh(tasks, values, left=left, color=color, hatch=hatch, edgecolor="white", linewidth=0.4,
                        label=f"stage {stage} · {STAGES[stage].lower()}")  # fmt: skip
                left = [a + b for a, b in zip(left, values)]
        ax.set_xlabel("Container time per task (hours, summed over its jobs)")
        ax.set_title("Time per task by stage", loc="left")
        ax.tick_params(axis="y", labelsize=6)
        ax.margins(y=0.01)
        ax.legend(loc="lower right")
        fig.savefig(path)
    return fig


def report(cfg: Config) -> Path:
    run = cfg.output
    info = json.loads((run / "run.json").read_text())
    read = lambda name: read_csv(run / name) if (run / name).exists() else []  # noqa: E731
    samples, pairs, runs, results = read("samples.csv"), read("pairs.csv"), read("runs.csv"), read("pair_results.csv")
    tests, coverage, roles, bench, timing = read("tests.csv"), read("coverage.csv"), read("roles.csv"), read("benchmark.csv"), read("timing.csv")  # fmt: skip
    figures = run / "figures"
    figures.mkdir(exist_ok=True)
    md = [f"# PatchDiffTest {info['set']} / {info['run']}\n",
          f"Run made {info['created'][:10]} from commit `{info['commit']}`; model `{info['model']}`. "
          f"{len(samples)} tasks, {len(pairs)} pairs."
          + (f" Stage 3 results reused from {info['stage3_reused_from']}." if info.get("stage3_reused_from") else "")
          + (f"\n\n{info['note']}" if info.get("note") else "") + "\n"]  # fmt: skip

    md.append("\n## Time\n\n")
    rows = []
    for n, name in STAGES.items():
        calls = info["stages"].get(n, [])
        jobs = [float(t["seconds"]) for t in timing if t["stage"] == n and t["seconds"]]
        wall = sum(c["seconds"] for c in calls if c.get("seconds") is not None)
        rows.append([f"{n} · {name}", len(calls) or "–", hours(wall) if calls else "not recorded",
                     len(jobs) or "–", hours(sum(jobs)) if jobs else "–", hours(median(jobs)) if jobs else "–",
                     hours(max(jobs)) if jobs else "–"])  # fmt: skip
    md.append(table(["Stage", "Invocations", "Wall time", "Jobs timed", "Container time", "Median job", "Longest job"], rows))  # fmt: skip
    md.append("\nWall time is the time from start to end of each invocation of the stage, summed over invocations; "
              "container time sums the jobs, which run in parallel.\n")  # fmt: skip
    per_task = defaultdict(float)
    for t in timing:
        if t["seconds"] and t["stage"] in ("3", "4", "5"):
            per_task[t["instance_id"]] += float(t["seconds"])
    if per_task:
        top = sorted(per_task.items(), key=lambda x: -x[1])[:5]
        md.append(f"\nPer task, stages 3-5 together: median {hours(median(per_task.values()))}, longest "
                  + ", ".join(f"{i} ({hours(s)})" for i, s in top) + ".\n")  # fmt: skip
        time_figure(timing, figures / "time_per_task.png")
        plt.close("all")
        md.append("\n![Time per task by stage](figures/time_per_task.png)\n")

    if runs:
        md.append("\n## Tokens and cost (stage 4)\n\n")
        num = lambda key: [float(r[key]) for r in runs if r.get(key) not in (None, "")]  # noqa: E731
        rows = [[key.replace("_", " "), f"{sum(v):,.0f}" if key != "cost" else f"${sum(v):.2f}",
                 f"{median(v):,.0f}" if key != "cost" else f"${median(v):.3f}",
                 f"{max(v):,.0f}" if key != "cost" else f"${max(v):.3f}"]
                for key in ("cost", "steps", "prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens", "seconds")
                if (v := num(key))]  # fmt: skip
        md.append(table(["", "Total", "Median per pair", "Most per pair"], rows))
        per = defaultdict(float)
        for r in runs:
            per[r["instance_id"]] += float(r["cost"])
        md.append(f"\nCost per task (three pairs): median ${median(per.values()):.3f}, most ${max(per.values()):.3f}. "
                  f"Verdicts: {dict(Counter(r['verdict'] for r in runs))}.\n")  # fmt: skip

    if roles:
        md.append("\n## Benchmark and roles (stage 3)\n\n")
        classes = Counter(r["outcome_class"] for r in {r["instance_id"]: r for r in roles}.values())
        excluded = [r["instance_id"] for r in bench if r["patch"] == "gold" and json.loads(r.get("excluded_tests") or "[]")]
        md.append(f"Outcome classes of the tasks: {dict(classes)}. Pair roles: {dict(Counter(r['role'] for r in roles))}. "
                  f"Benchmark tests failing under the gold patch, left out of the pass check: "
                  f"{', '.join(excluded) or 'none'}.\n")  # fmt: skip

    if results:
        md.append("\n## Pair results (stage 5)\n\n")
        rows = [[role] + [sum(r["role"] == role and r["result"] == res for r in results) for res in RESULTS] +
                [sum(r["role"] == role for r in results)] for role in ROLES]  # fmt: skip
        rows.append(["all"] + [sum(r["result"] == res for r in results) for res in RESULTS] + [len(results)])
        md.append(table(["Role", *RESULTS, "pairs"], rows))
        results_figure(results, figures / "results_by_role.png")
        plt.close("all")
        md.append("\n![Pair results by role](figures/results_by_role.png)\n")
        odd = [r for r in results if r["result"] in ("error", "flagged difference only")
               or r["role"] == "negative control" and r["result"] != "no difference"
               or r["role"] == "pass × fail" and r["result"] != "valid difference"]  # fmt: skip
        md.append("\nPairs to look at (errors, flagged-only results, controls with an unexpected result): "
                  + ("; ".join(f"{r['instance_id']} {r['pair']} ({r['role']}: {r['result']}, {r['reason']})" for r in odd) or "none")
                  + ".\n")  # fmt: skip

    if tests:
        differing = [t for t in tests if t["differs"] == "True"]
        unstable = [t for t in tests if "False" in (t["stable_base"], t["stable_patch_1"], t["stable_patch_2"])]
        marks = Counter(m for t in differing for m in (t["marks"].split() or ["none"]))
        flags = Counter(f for t in differing for f in t["flags"].split())
        sims = [float(t["similarity"]) for t in tests]
        md.append("\n## Generated tests (stage 5)\n\n")
        md.append(f"{len(tests)} tests in {len({(t['instance_id'], t['pair']) for t in tests})} pairs; {len(differing)} "
                  f"differ stably between the patches, {len(unstable)} are unstable under some version. Flags among "
                  f"differing tests: {dict(flags) or 'none'}. Marks: {dict(marks)}. Similarity to the closest developer "
                  f"test: median {median(sims):.2f}, highest {max(sims):.2f}; "
                  f"{sum(t['reused'] == 'True' for t in tests)} count as reused.\n")  # fmt: skip
    if coverage:
        valid = {(r["instance_id"], r["pair"]) for r in results if r["result"] == "valid difference"}
        in_valid = [c for c in coverage if (c["instance_id"], c["pair"]) in valid]
        md.append(f"\nTarget coverage: {sum(c['reached'] == 'True' for c in coverage)} of {len(coverage)} targets "
                  f"reached; in pairs with a valid difference {sum(c['reached'] == 'True' for c in in_valid)} of "
                  f"{len(in_valid)}.\n")  # fmt: skip
    errors = sorted(run.glob("errors_stage*.txt"))
    if errors:
        md.append("\nError logs: " + ", ".join(f"`{e.name}`" for e in errors) + ".\n")
    (run / "SUMMARY.md").write_text("".join(md))
    print(f"report: {run / 'SUMMARY.md'}")
    return run / "SUMMARY.md"
