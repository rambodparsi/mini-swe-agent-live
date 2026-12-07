"""Level 1: the 300 tasks, no agents. One function per analysis: draws its figures into `out` and returns
{"values": numbers quoted in the text, "tables": {name: DataFrame}}."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from minilab.tasks_agents.data import Data
from minilab.tasks_agents.plotting import (
    COL,
    DARK,
    GREY,
    LAB,
    RAMP4,
    bar_labels,
    heat,
    letters,
    log_axis,
    plt,
    save,
    strip,
)

ORDER3 = ["bug fix", "feature request", "refactor/other"]
LABELS = {  # label → (column, classes most → least helpful to the solver, readable names, meaning per class)
    "Clarity (SWE-bench Verified Q1.1)": ("clarity", [0, 1, 2, 3], ["0 well specified", "1 some gaps", "2 vague", "3 unclear"]),
    "Description quality (Agentless)": ("description_quality", ["repro", "partial_repro", "nl_enough", "insufficient"],
                                        ["reproducible example", "partial example", "text is enough", "not enough info"]),
    "Solution in description (Agentless)": ("solution_in_description", ["exact_patch", "complete_nl", "partial", "none", "misleading"],
                                            ["exact patch", "complete in words", "partial", "none", "misleading"]),
    "Location: file (Agentless)": ("location_file", ["nl_exact", "stack_trace", "keywords", "none"], ["named exactly", "in stack trace", "keywords only", "not given"]),
    "Location: function (Agentless)": ("location_function", ["nl_exact", "stack_trace", "keywords", "none"], ["named exactly", "in stack trace", "keywords only", "not given"]),
    "Location: line (Agentless)": ("location_line", ["nl_exact", "stack_trace", "keywords", "none"], ["named exactly", "in stack trace", "keywords only", "not given"]),
}  # fmt: skip
FEATURES = {  # name → column; ordered scores for labels (my pick): higher = more of the named property
    "issue length (words)": "issue_words", "has traceback": "has_traceback", "description quality (repro = 3)": "dq_score",
    "clarity (0 = clear)": "clarity", "file location given": "loc_score", "solution in issue": "sol_score",
    "fix files": "gold_files", "fix hunks": "gold_hunks", "fix lines": "gold_lines", "F2P tests": "fail_to_pass",
    "P2P tests": "pass_to_pass", "creation date": "days",
}  # fmt: skip


def examples(t: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    return t[["instance_id", "repo"] + cols + ["link"]].reset_index(drop=True)


def quartiles(s: pd.Series) -> dict:
    return dict(
        min=s.min(), q1=s.quantile(0.25), median=s.median(), q3=s.quantile(0.75), max=s.max(), mean=round(s.mean(), 1)
    )


def composition(d: Data, out: Path) -> dict:
    t = d.tasks
    rc = t.repo.value_counts()
    types = t.task_type.value_counts()
    months = t.month.value_counts().sort_index()
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.8), gridspec_kw=dict(width_ratios=[1.4, 1.1, 1.1], wspace=0.7))
    top, vals = rc.head(12), list(rc.head(12).values) + [rc.iloc[12:].sum()]
    names = [r.split("/")[1] for r in top.index] + [f"other ({len(rc) - 12} repos)"]
    ax[0].barh(range(13)[::-1], vals, color=[DARK] * 12 + [GREY])
    ax[0].set_yticks(range(13)[::-1], names)
    for i, v in enumerate(vals):
        ax[0].text(v + 2, 12 - i, str(v), va="center", fontsize=7)
    ax[0].set(xlabel="Tasks", xlim=(0, max(vals) * 1.17), title=f"{len(rc)} repositories, two dominate")
    readable = types.rename(lambda s: s.replace("_", " "))
    ax[1].barh(readable.index[::-1], readable.values[::-1], color=DARK)
    for i, v in enumerate(readable.values[::-1]):
        ax[1].text(v + 3, i, str(v), va="center", fontsize=7)
    ax[1].set(xlabel="Tasks", xlim=(0, types.max() * 1.2), title="Mostly bug fixes")
    ax[2].bar([pd.Period(m).strftime("%b")[0] for m in months.index], months.values, color=DARK)
    ax[2].set(ylabel="Tasks", ylim=(0, months.max() * 1.2), title=f"{months.iloc[0]} tasks per month",
              xlabel=f"Issue month ({pd.Period(months.index[0]).strftime('%b %Y')} – {pd.Period(months.index[-1]).strftime('%b %Y')})")  # fmt: skip
    letters(ax)
    save(fig, out / "composition.png")
    repos = t.groupby("repo").agg(tasks=("instance_id", "size"), bug_fix=("task_type", lambda s: (s == "bug_fix").sum()),
                                  feature_request=("task_type", lambda s: (s == "feature_request").sum()),
                                  first_task=("instance_id", "first")).sort_values("tasks", ascending=False).reset_index()  # fmt: skip
    repos.insert(2, "share_%", (repos.tasks / len(t) * 100).round(1))
    per_type = t.sort_values("created").groupby("task_type").head(1)
    return dict(
        values=dict(n=len(t), repos=len(rc), top=rc.index[0], top_n=rc.iloc[0], second=rc.index[1], second_n=rc.iloc[1],
                    single=int((rc == 1).sum()), top2_share=round(rc.iloc[:2].sum() / len(t) * 100), types=types.to_dict(),
                    per_month=int(months.iloc[0]), months=len(months), first=months.index[0], last=months.index[-1],
                    ten_plus=int((rc >= 10).sum())),  # fmt: skip
        tables=dict(repositories=repos, task_types=types.rename_axis("task_type").reset_index(name="tasks").assign(share_pct=lambda x: (x.tasks / len(t) * 100).round(1)),
                    months=months.rename_axis("month").reset_index(name="tasks"), examples=examples(per_type, ["task_type", "created"])),
    )  # fmt: skip


def issue_text(d: Data, out: Path) -> dict:
    t = d.tasks
    iw = t.issue_words
    flags = {"has code block": "has_code_block", "has traceback": "has_traceback",
             "states expected vs actual": "has_expected_actual", "names a changed file": "mentions_gold_file",
             "names a changed function": "mentions_gold_function", "links a PR/commit": "has_pr_or_commit_link"}  # fmt: skip
    share = {k: t[v].mean() * 100 for k, v in flags.items()}
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw=dict(wspace=0.9, width_ratios=[1, 1.2]))
    ax[0].hist(iw, bins=np.logspace(np.log10(max(iw.min(), 1)), np.log10(iw.max()), 25), color=DARK)
    log_axis(ax[0], "x")
    ax[0].axvline(iw.median(), color=GREY, ls="--", lw=1)
    ax[0].set(xlabel="Issue length (words, log scale)", ylabel="Tasks", title=f"Median issue: {iw.median():.0f} words")
    keys = list(share)[::-1]
    ax[1].barh(keys, [share[k] for k in keys], color=DARK)
    for i, k in enumerate(keys):
        ax[1].text(share[k] + 2, i, f"{share[k]:.0f}%", va="center", fontsize=7)
    ax[1].set(xlim=(0, 100), xlabel="Issues (%)", title="What the issue gives the solver")
    letters(ax)
    save(fig, out / "issue_text.png")
    props = pd.DataFrame(
        [dict(property=k, column=v, tasks=int(t[v].sum()), share_pct=round(share[k], 1)) for k, v in flags.items()]
    )
    hints = t.hints_words > 0
    longest = t.nlargest(3, "issue_words")
    shortest = t.nsmallest(3, "issue_words")
    return dict(
        values=dict(q=quartiles(iw), share={k: round(v) for k, v in share.items()}, hints=round(hints.mean() * 100),
                    hints_median=t.loc[hints, "hints_words"].median(), over_500=round((iw > 500).mean() * 100),
                    ami_hints=round(t["got_hints_ami-agent"].mean() * 100),
                    ami_tests=round(t["got_test_names_ami-agent"].mean() * 100)),  # fmt: skip
        tables=dict(properties=props, length=pd.DataFrame([quartiles(iw)]),
                    examples=examples(pd.concat([shortest, longest]), ["issue_words", "has_traceback", "clarity"])),
    )  # fmt: skip


def fix_size(d: Data, out: Path) -> dict:
    t = d.tasks
    gl = t.gold_lines
    buckets = (
        pd.cut(t.gold_files, [0, 1, 3, 10**6], labels=["1 file", "2–3 files", "4+ files"]).value_counts().sort_index()
    )
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw=dict(wspace=0.45, width_ratios=[1.4, 1]))
    ax[0].hist(gl, bins=np.logspace(0, np.log10(gl.max()), 25), color=DARK)
    log_axis(ax[0], "x")
    ax[0].axvline(gl.median(), color=GREY, ls="--", lw=1)
    ax[0].text(
        0.98, 0.95, f"median {gl.median():.0f} lines", transform=ax[0].transAxes, ha="right", fontsize=7, color=DARK
    )
    ax[0].set(
        xlabel="Gold fix size (changed lines, log scale)",
        ylabel="Tasks",
        title="Fix size spans three orders of magnitude",
    )
    ax[1].bar(buckets.index.astype(str), buckets.values, color=DARK)
    for i, v in enumerate(buckets.values):
        ax[1].text(i, v + 2, f"{v} ({v / len(t) * 100:.0f}%)", ha="center", fontsize=7)
    ax[1].set(ylabel="Tasks", ylim=(0, buckets.max() * 1.15), title="Most fixes touch 1–3 files")
    letters(ax)
    save(fig, out / "fix_size.png")
    summary = pd.DataFrame({name: quartiles(t[c]) for name, c in [("changed lines", "gold_lines"), ("lines added", "gold_lines_added"),
                            ("lines removed", "gold_lines_removed"), ("files", "gold_files"), ("hunks", "gold_hunks"), ("functions", "gold_functions")]}).T  # fmt: skip
    return dict(
        values=dict(q=quartiles(gl), over_100=round((gl > 100).mean() * 100), buckets={k: int(v) for k, v in buckets.items()},
                    hunks=t.gold_hunks.median(), functions=t.gold_functions.median(), one_line=int((gl <= 2).sum())),  # fmt: skip
        tables=dict(summary=summary.rename_axis("measure").reset_index(),
                    largest=examples(t.nlargest(5, "gold_lines"), ["gold_lines", "gold_files", "task_type"]),
                    smallest=examples(t.nsmallest(5, "gold_lines"), ["gold_lines", "gold_files", "task_type"])),
    )  # fmt: skip


def tests(d: Data, out: Path) -> dict:
    t = d.tasks
    f2p, gl = t.fail_to_pass, t.gold_lines
    rho, p = stats.spearmanr(f2p, gl)
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw=dict(wspace=0.4))
    ax[0].hist(f2p, bins=np.logspace(0, np.log10(f2p.max() + 1), 20), color=DARK)
    log_axis(ax[0], "x")
    ax[0].set(
        xlabel="Tests that must flip to passing (F2P)",
        ylabel="Tasks",
        title=f"{(f2p == 1).mean() * 100:.0f}% of tasks are checked by 1 test",
    )
    ax[1].scatter(gl, f2p, s=8, color=DARK, alpha=0.5, lw=0)
    log_axis(ax[1], "x")
    log_axis(ax[1], "y")
    ax[1].text(0.03, 0.95, f"Spearman ρ = {rho:.2f}", transform=ax[1].transAxes, fontsize=7, va="top")
    ax[1].set(xlabel="Gold fix size (changed lines)", ylabel="F2P tests", title="Bigger fixes have more tests (weakly)")
    ax[1].margins(0.04)
    letters(ax)
    save(fig, out / "tests.png")
    bins = pd.cut(f2p, [0, 1, 3, 10, 10**6], labels=["1", "2–3", "4–10", "> 10"]).value_counts().sort_index()
    return dict(
        values=dict(f2p=quartiles(f2p), p2p=quartiles(t.pass_to_pass), one=round((f2p == 1).mean() * 100), rho=round(rho, 2), p=f"{p:.1g}",
                    bins={k: int(v) for k, v in bins.items()}),  # fmt: skip
        tables=dict(summary=pd.DataFrame({"F2P tests": quartiles(f2p), "P2P tests": quartiles(t.pass_to_pass)}).T.rename_axis("tests").reset_index(),
                    f2p_bins=bins.rename_axis("F2P tests").reset_index(name="tasks"),
                    most_tests=examples(t.nlargest(5, "fail_to_pass"), ["fail_to_pass", "gold_lines"])),
    )  # fmt: skip


def llm_labels(d: Data, out: Path) -> dict:
    t = d.tasks
    rows = [dict(label=label, column=col, cls=c, name=name, tasks=int((t[col] == c).sum()), share_pct=round((t[col] == c).mean() * 100, 1))
            for label, (col, classes, names) in LABELS.items() for c, name in zip(classes, names)]  # fmt: skip
    table = pd.DataFrame(rows).rename(columns={"cls": "class"})
    fig, axs = plt.subplots(4, 1, figsize=(7.2, 4.4), gridspec_kw=dict(hspace=1.6, height_ratios=[1, 1, 1, 2.4]))
    ramp5 = RAMP4 + ["#D97706"]
    groups = [(["Clarity (SWE-bench Verified Q1.1)"], ["Clarity"]), (["Description quality (Agentless)"], ["Description quality"]),
              (["Solution in description (Agentless)"], ["Solution in description"]),
              ([k for k in LABELS if k.startswith("Location")], ["Location: file", "Location: function", "Location: line"])]  # fmt: skip
    for ax, (keys, rows_) in zip(axs, groups):
        col, classes, names = LABELS[keys[0]]
        colors = (ramp5 if len(classes) == 5 else RAMP4)[: len(classes)]
        left = np.zeros(len(keys))
        for j, (c, name) in enumerate(zip(classes, names)):
            v = np.array([(t[LABELS[k][0]] == c).mean() * 100 for k in keys])
            ax.barh(range(len(keys)), v, left=left, color=colors[j], label=name, height=0.7)
            for i, (x, lo) in enumerate(zip(v, left)):
                if x >= 6:
                    ax.text(
                        lo + x / 2,
                        i,
                        f"{x:.0f}%",
                        ha="center",
                        va="center",
                        fontsize=7,
                        color="white" if j < 2 else DARK,
                    )
            left += v
        ax.set(xlim=(0, 100))
        ax.set_yticks(range(len(keys)), rows_)
        ax.invert_yaxis()
        ax.legend(ncol=len(classes), loc="lower left", bbox_to_anchor=(0, 1.0), handlelength=1, columnspacing=0.9)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    for ax in axs[:3]:
        ax.set_xticklabels([])
    axs[3].set_xlabel("Tasks (%)")
    save(fig, out / "labels.png")
    pct = lambda col, c: round((t[col] == c).mean() * 100)  # noqa: E731
    return dict(
        values=dict(clear=pct("clarity", 0), gaps=pct("clarity", 1), vague=round((t.clarity >= 2).mean() * 100), repro=pct("description_quality", "repro"),
                    insufficient=pct("description_quality", "insufficient"), sol_none=pct("solution_in_description", "none"),
                    partial=pct("solution_in_description", "partial"), complete=round(t.solution_in_description.isin(["complete_nl", "exact_patch"]).mean() * 100),
                    misleading=pct("solution_in_description", "misleading"), file_named=round(t.location_file.isin(["nl_exact", "stack_trace"]).mean() * 100),
                    line_none=pct("location_line", "none"), func_named=round(t.location_function.isin(["nl_exact", "stack_trace"]).mean() * 100)),  # fmt: skip
        tables=dict(labels=table, examples=examples(t[t.solution_in_description.isin(["exact_patch", "misleading"])].head(6), ["solution_in_description", "clarity"])),
    )  # fmt: skip


def scores(t: pd.DataFrame) -> pd.DataFrame:
    return t.assign(dq_score=t.description_quality.map({"repro": 3, "partial_repro": 2, "nl_enough": 1, "insufficient": 0}),
                    sol_score=t.solution_in_description.map({"none": 0, "partial": 1, "complete_nl": 2, "exact_patch": 3}),
                    loc_score=t.location_file.map({"none": 0, "keywords": 1, "stack_trace": 2, "nl_exact": 2}))  # fmt: skip


def correlations(d: Data, out: Path) -> dict:
    x = scores(d.tasks)[list(FEATURES.values())].astype(float)
    names = list(FEATURES)
    rho = x.corr(method="spearman").values
    pv = np.array([[stats.spearmanr(x[a], x[b], nan_policy="omit")[1] for b in x] for a in x])
    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    n = len(names)
    im = ax.imshow(np.where(np.triu(np.ones((n, n)), 0) == 1, np.nan, rho), cmap="RdBu_r", vmin=-1, vmax=1)
    for i in range(n):
        for j in range(i):
            label = f"{rho[i, j]:.2f}".replace("0.", ".").replace("-.", "−.") + ("" if pv[i, j] < 0.05 else "·")
            ax.text(j, i, label, ha="center", va="center", fontsize=7, color="white" if abs(rho[i, j]) > 0.5 else DARK)
    ax.set_xticks(range(n), names, rotation=45, ha="right")
    ax.set_yticks(range(n), names)
    ax.set(
        xlim=(-0.5, n - 1.5),
        ylim=(n - 0.5, 0.5),
        title="Fix-size measures cluster; clarity and size overlap only weakly",
    )
    for s in ax.spines.values():
        s.set_visible(False)
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, ticks=[-1, -0.5, 0, 0.5, 1]).set_label(
        "Spearman ρ (· = p ≥ 0.05)"
    )
    save(fig, out / "correlations.png")
    pairs = pd.DataFrame([dict(feature_a=names[i], feature_b=names[j], rho=round(rho[i, j], 3), p=float(f"{pv[i, j]:.3g}"))
                          for i in range(n) for j in range(i)]).sort_values("rho", key=abs, ascending=False)  # fmt: skip

    def get(a: str, b: str) -> dict:
        i, j = names.index(a), names.index(b)
        return dict(rho=round(rho[i, j], 2), p=f"{pv[i, j]:.1g}")

    return dict(
        values=dict(
            files_hunks=get("fix hunks", "fix files"),
            hunks_lines=get("fix lines", "fix hunks"),
            files_lines=get("fix lines", "fix files"),
            clarity_lines=get("fix lines", "clarity (0 = clear)"),
            dq_lines=get("fix lines", "description quality (repro = 3)"),
            dq_clarity=get("clarity (0 = clear)", "description quality (repro = 3)"),
            length_lines=get("fix lines", "issue length (words)"),
            f2p_files=get("F2P tests", "fix files"),
            date_max=round(np.nanmax(np.abs(rho[-1, :-1])), 2),
            significant=int((pairs.p < 0.05).sum()),
            pairs=len(pairs),
        ),  # fmt: skip
        tables=dict(pairs=pairs.reset_index(drop=True)),
    )


def task_type(d: Data, out: Path) -> dict:
    t = d.tasks
    groups = {g: t[t.type3 == g] for g in ORDER3}
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw=dict(wspace=0.35))
    strip(
        ax[0],
        ORDER3,
        [g.gold_lines for g in groups.values()],
        [DARK] * 3,
        [f"{k}\n(n={len(g)})" for k, g in groups.items()],
    )
    for i, g in enumerate(groups.values()):
        ax[0].text(
            i + 0.3, g.gold_lines.median(), f"{g.gold_lines.median():g}", va="center", fontsize=7, color="#2563EB"
        )
    ax[0].set(ylabel="Gold fix size (changed lines)", title="Feature requests need bigger fixes")
    unclear = [(g.clarity >= 1).mean() * 100 for g in groups.values()]
    repro = [(g.description_quality == "repro").mean() * 100 for g in groups.values()]
    x, w = np.arange(3), 0.36
    ax[1].bar(x - w / 2, unclear, w, color="#93C5FD", label="clarity ≥ 1 (not fully clear)")
    ax[1].bar(x + w / 2, repro, w, color="#1E3A8A", label="has reproducible example")
    bar_labels(ax[1], x - w / 2, unclear)
    bar_labels(ax[1], x + w / 2, repro)
    ax[1].set_xticks(x, ORDER3)
    ax[1].set(ylim=(0, 115), ylabel="Tasks (%)", title="Feature requests rarely include a reproduction")
    ax[1].legend(loc="upper right")
    letters(ax)
    save(fig, out / "task_type.png")
    bug, feat = groups["bug fix"], groups["feature request"]
    table = pd.DataFrame([dict(task_type=k, tasks=len(g), median_fix_lines=g.gold_lines.median(), median_fix_files=g.gold_files.median(),
                               clarity_ge1_pct=round((g.clarity >= 1).mean() * 100, 1), reproducible_example_pct=round((g.description_quality == "repro").mean() * 100, 1),
                               traceback_pct=round(g.has_traceback.mean() * 100, 1), median_issue_words=g.issue_words.median()) for k, g in groups.items()])  # fmt: skip
    odds, fp = stats.fisher_exact(pd.crosstab(t.type3 == "feature request", t.clarity >= 1).values)
    return dict(
        values=dict(bug=len(bug), feat=len(feat), bug_lines=bug.gold_lines.median(), feat_lines=feat.gold_lines.median(),
                    mw_p=f"{stats.mannwhitneyu(bug.gold_lines, feat.gold_lines).pvalue:.1g}", odds=round(odds, 1), fisher_p=f"{fp:.1g}",
                    bug_unclear=round(unclear[0]), feat_unclear=round(unclear[1]), bug_repro=round(repro[0]), feat_repro=round(repro[1]),
                    bug_tb=round(bug.has_traceback.mean() * 100), feat_tb=round(feat.has_traceback.mean() * 100)),  # fmt: skip
        tables=dict(by_type=table, examples=examples(t.groupby("type3").apply(lambda g: g.nlargest(2, "gold_lines"), include_groups=False).reset_index(level=0), ["type3", "gold_lines", "clarity"])),
    )  # fmt: skip


def repositories(d: Data, out: Path) -> dict:
    t = d.tasks
    big = t.repo.value_counts()
    big = big[big >= 7].index
    rp = t[t.repo.isin(big)].groupby("repo").agg(tasks=("instance_id", "size"), median_fix_lines=("gold_lines", "median"), median_fix_files=("gold_files", "median"),
          clarity0_pct=("clarity", lambda s: (s == 0).mean() * 100), reproducible_pct=("description_quality", lambda s: (s == "repro").mean() * 100),
          median_f2p=("fail_to_pass", "median"), gold_passes_pct=("gold_passes", lambda s: s.mean() * 100)).sort_values("tasks", ascending=False)  # fmt: skip
    cols = {"tasks": "tasks", "median fix\nlines": "median_fix_lines", "median fix\nfiles": "median_fix_files", "clarity 0\n(%)": "clarity0_pct",
            "reproducible\nexample (%)": "reproducible_pct", "median F2P\ntests": "median_f2p", "gold passes\n(%)": "gold_passes_pct"}  # fmt: skip
    v = rp[list(cols.values())]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    heat(ax, v.values, [r.split("/")[1] for r in v.index], list(cols), fmt=lambda x: f"{x:.0f}" if x >= 10 or float(x).is_integer() else f"{x:.1f}",
         vmax=1.15, colors=v.rank(pct=True).values)  # fmt: skip
    ax.set_title("Repositories differ most in how clearly issues are written", pad=34)
    save(fig, out / "repositories.png")
    kw = lambda c: f"{stats.kruskal(*[t.loc[t.repo == r, c] for r in big]).pvalue:.1g}"  # noqa: E731
    return dict(
        values=dict(
            n_repos=len(big),
            n_tasks=int(t.repo.isin(big).sum()),
            p_lines=kw("gold_lines"),
            p_clarity=kw("clarity"),
            p_f2p=kw("fail_to_pass"),
            clearest=rp.clarity0_pct.idxmax().split("/")[1],
            clearest_pct=round(rp.clarity0_pct.max()),
            least=rp.clarity0_pct.idxmin().split("/")[1],
            least_pct=round(rp.clarity0_pct.min()),
            worst_gold=rp.gold_passes_pct.idxmin().split("/")[1],
            worst_gold_pct=round(rp.gold_passes_pct.min()),
        ),  # fmt: skip
        tables=dict(profiles=rp.round(1).reset_index()),
    )


def gold_failures(d: Data, out: Path) -> dict:
    t, runs = d.tasks, d.runs
    fail = t[~t.gold_passes]
    per_repo = t.groupby("repo").gold_passes.agg(tasks="size", passes="sum")
    per_repo["fails"] = per_repo.tasks - per_repo.passes
    per_repo = per_repo[per_repo.fails > 0].sort_values(["fails", "tasks"])
    solved = runs[~runs.gold_passes].groupby("agent").resolved.sum()
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw=dict(wspace=0.9, width_ratios=[1.5, 1]))
    y = np.arange(len(per_repo))
    ax[0].barh(y, per_repo.fails, color="#D97706", label="gold fails")
    ax[0].barh(y, per_repo.passes, left=per_repo.fails, color="#D1D5DB", label="gold passes")
    ax[0].set_yticks(y, [r.split("/")[1] for r in per_repo.index])
    ax[0].set(xlabel="Tasks", title=f"{len(fail)} gold failures in {len(per_repo)} repositories")
    ax[0].legend(loc="lower right")
    keys = ["tianxi", "ami", "mini"]
    ax[1].barh([LAB[k] for k in keys], solved.reindex(keys).values, color=[COL[k] for k in keys])
    for i, k in enumerate(keys):
        ax[1].text(solved[k] + 0.5, i, str(solved[k]), va="center", fontsize=7)
    ax[1].set(
        xlim=(0, len(fail)),
        xlabel=f"Resolved (of {len(fail)} gold-failing tasks)",
        title="Leaderboard runs still solve some",
    )
    letters(ax)
    save(fig, out / "gold_failures.png")
    rows = []
    for name, c in [("fix lines", "gold_lines"), ("fix files", "gold_files"), ("F2P tests", "fail_to_pass"), ("P2P tests", "pass_to_pass"),
                    ("issue words", "issue_words"), ("clarity", "clarity")]:  # fmt: skip
        a, b = t.loc[t.gold_passes, c], t.loc[~t.gold_passes, c]
        rows.append(
            dict(
                feature=name,
                median_gold_passes=a.median(),
                median_gold_fails=b.median(),
                mann_whitney_p=float(f"{stats.mannwhitneyu(a, b).pvalue:.3g}"),
            )
        )
    by_agent = runs[~runs.gold_passes].pivot(index="instance_id", columns="agent", values="resolved")
    listing = fail.merge(by_agent.reset_index(), on="instance_id")[
        ["instance_id", "repo", "gold_lines", "fail_to_pass", "mini", "ami", "tianxi", "link"]
    ]
    compare = pd.DataFrame(rows)
    return dict(
        values=dict(
            n=len(fail),
            repos=len(per_repo),
            solved={k: int(v) for k, v in solved.items()},
            closest=compare.sort_values("mann_whitney_p").iloc[0].to_dict(),
            all_fail=[r.split("/")[1] for r, x in per_repo.iterrows() if x.passes == 0],
        ),  # fmt: skip
        tables=dict(
            comparison=compare,
            failing_tasks=listing.rename(columns={k: f"resolved_{k}" for k in ["mini", "ami", "tianxi"]}),
        ),
    )


def typology(d: Data, out: Path) -> dict:
    t = d.tasks
    grid = pd.crosstab(t.spec, t["size"]).loc[["well specified", "under-specified"], ["small fix", "large fix"]]
    odds, p = stats.fisher_exact(grid.loc[["under-specified", "well specified"], ["large fix", "small fix"]].values)
    cut = t.gold_lines.median()
    fig, ax = plt.subplots(figsize=(3.8, 2.9))
    ax.imshow(grid.values, cmap="Blues", vmin=0, vmax=grid.values.max() * 1.5)
    for i in range(2):
        for j in range(2):
            v = grid.iloc[i, j]
            ax.text(
                j,
                i,
                f"{v}\n({v / len(t) * 100:.0f}%)",
                ha="center",
                va="center",
                fontsize=9,
                color="white" if v > grid.values.max() * 0.8 else DARK,
            )
    ax.set_xticks([0, 1], [f"small fix\n(≤ {cut:g} lines)", f"large fix\n(> {cut:g} lines)"])
    ax.set_yticks([0, 1], ["well specified\n(clarity 0)", "under-specified\n(clarity ≥ 1)"])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(f"Under-specified tasks are more often large\n(odds ratio {odds:.1f}, Fisher p = {p:.1g})")
    save(fig, out / "typology.png")
    ex = t.sort_values("created").groupby("typology").head(2).sort_values("typology")
    return dict(
        values=dict(
            cut=cut,
            grid={f"{a} / {b}": int(grid.loc[a, b]) for a in grid.index for b in grid.columns},
            odds=round(odds, 1),
            p=f"{p:.1g}",
        ),
        tables=dict(
            counts=grid.rename_axis("specification").reset_index(),
            examples=examples(ex, ["typology", "clarity", "gold_lines"]),
        ),
    )


def vs_published(d: Data, out: Path) -> dict:
    t = d.tasks
    rows = [("exact patch in issue", (t.solution_in_description == "exact_patch").mean() * 100, 4.3, "SWE-bench Lite, Agentless (Xia et al. 2024)"),
            ("missing critical info", (t.description_quality == "insufficient").mean() * 100, 10.0, "SWE-bench Lite, Agentless (Xia et al. 2024)"),
            ("misleading solution", (t.solution_in_description == "misleading").mean() * 100, 5.0, "SWE-bench Lite, Agentless (Xia et al. 2024)"),
            ("under-specified (severity 2–3)", (t.clarity >= 2).mean() * 100, 38.3, "SWE-bench, SWE-bench Verified report (Chowdhury et al. 2024)")]  # fmt: skip
    table = pd.DataFrame(rows, columns=["problem", "ours_pct", "published_pct", "published_source"]).round(1)
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    x, w = np.arange(len(table)), 0.36
    ax.bar(
        x - w / 2,
        table.published_pct,
        w,
        color=GREY,
        label="published: SWE-bench Lite (Agentless) / SWE-bench (Verified report)",
    )
    ax.bar(x + w / 2, table.ours_pct, w, color="#1E3A8A", label="ours: SWE-bench-Live lite (GPT-5.1 labels)")
    bar_labels(ax, x - w / 2, table.published_pct, "{:.1f}", dy=1)
    bar_labels(ax, x + w / 2, table.ours_pct, "{:.1f}", dy=1)
    ax.set_xticks(x, table.problem)
    ax.set(ylabel="Tasks (%)", ylim=(0, 48), title="Live lite looks at least as well specified as the older benchmarks")
    ax.legend(loc="upper left")
    save(fig, out / "vs_published.png")
    return dict(values=dict(rows=table.to_dict("records")), tables=dict(comparison=table))


ANALYSES = {
    "1.1": composition, "1.2": issue_text, "1.3": fix_size, "1.4": tests, "1.5": llm_labels, "1.7": correlations,
    "1.8": task_type, "1.9": repositories, "1.10": gold_failures, "1.11": typology, "1.12": vs_published,
}  # fmt: skip
