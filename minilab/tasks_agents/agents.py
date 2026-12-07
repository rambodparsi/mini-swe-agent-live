"""Level 2: the three agents. One function per analysis: draws its figures into `out` and returns
{"values": numbers quoted in the text, "tables": {name: DataFrame}}."""

import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

from minilab.tasks_agents.data import AGENTS, Data, K, wilson
from minilab.tasks_agents.plotting import (
    COL,
    DARK,
    GREY,
    LAB,
    LIGHT,
    SHORT,
    heat,
    letters,
    log_axis,
    plt,
    save,
    stacked_h,
    strip,
)  # fmt: skip

OUTCOMES = {
    "resolved": "#1E3A8A",
    "patch fails tests": "#93C5FD",
    "empty patch": "#D97706",
    "evaluation error": "#6B7280",
}
LOCATED = {"all gold files": "#1E3A8A", "some gold files": "#93C5FD", "no gold file": LIGHT}
STEP_LIMIT, COST_LIMIT = 100, 2.0  # minilab/configs/swelive.yaml


def resolved_matrix(d: Data, gold_only: bool = True) -> pd.DataFrame:
    runs = d.runs[d.runs.gold_passes] if gold_only else d.runs
    return runs.pivot(index="instance_id", columns="agent", values="resolved")[K]


def link(d: Data, ids) -> pd.DataFrame:
    return d.tasks.set_index("instance_id").loc[list(ids), ["repo", "link"]].reset_index()


def resolve_rates(d: Data, out: Path) -> dict:
    rows = []
    for k in K:
        for name, m in [("all tasks", resolved_matrix(d, False)), ("gold-passing tasks", resolved_matrix(d))]:
            s, n = int(m[k].sum()), len(m)
            lo, hi = wilson(s, n)
            rows.append(dict(agent=LAB[k], model=AGENTS[k].model, tasks=name, resolved=s, n=n, rate_pct=round(s / n * 100, 1),
                             ci_low_pct=round(lo * 100, 1), ci_high_pct=round(hi * 100, 1)))  # fmt: skip
    table = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(7.2, 2.5))
    for i, k in enumerate(K):
        for j, (name, alpha) in enumerate([("all tasks", 0.45), ("gold-passing tasks", 1)]):
            r = table[(table.agent == LAB[k]) & (table.tasks == name)].iloc[0]
            y = i + (j - 0.5) * 0.36
            ax.barh(y, r.rate_pct, 0.34, color=COL[k], alpha=alpha)
            ax.errorbar(
                r.rate_pct,
                y,
                xerr=[[r.rate_pct - r.ci_low_pct], [r.ci_high_pct - r.rate_pct]],
                color=DARK,
                lw=1,
                capsize=2,
            )
            ax.text(r.ci_high_pct + 1, y, f"{r.rate_pct:.0f}% ({r.resolved}/{r.n})", va="center", fontsize=7)
    ax.set_yticks(range(3), [f"{LAB[k]}\n{AGENTS[k].model}" for k in K])
    ax.invert_yaxis()
    ax.set(xlim=(0, 100), xlabel="Tasks resolved (%), 95% Wilson interval")
    ax.text(
        1.0,
        1.02,
        "light = all tasks · dark = gold-passing tasks",
        transform=ax.transAxes,
        ha="right",
        fontsize=7,
        color=DARK,
    )
    order = sorted(
        K, key=lambda k: -table[(table.agent == LAB[k]) & (table.tasks == "gold-passing tasks")].rate_pct.iloc[0]
    )
    ax.set_title(" > ".join(LAB[k] for k in order))
    save(fig, out / "resolve_rates.png")
    rate = {LAB[k]: table[(table.agent == LAB[k])].set_index("tasks").to_dict("index") for k in K}
    return dict(values=dict(rate=rate, n_all=len(d.tasks), n_gold=len(d.gold)), tables=dict(rates=table))


def overlap(d: Data, out: Path) -> dict:
    m = resolved_matrix(d)
    combo = m.apply(lambda r: tuple(k for k in K if r[k]), axis=1)
    counts = combo.value_counts()
    order = sorted(counts.index, key=lambda c: (len(c) == 0, -counts[c]))
    fig, (a1, a2) = plt.subplots(
        2, 1, figsize=(7.2, 3.6), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1], hspace=0.08)
    )
    x = np.arange(len(order))
    vals = [counts[c] for c in order]
    a1.bar(x, vals, color=[COL[c[0]] if len(c) == 1 else GREY if not c else DARK for c in order], width=0.6)
    for xi, v in zip(x, vals):
        a1.text(xi, v + 1.5, str(v), ha="center", fontsize=7)
    a1.set(ylabel="Tasks", ylim=(0, max(vals) * 1.18))
    a1.set_title(f"{counts.get(tuple(K), 0)} tasks solved by all three; {int(m.any(axis=1).sum())}/{len(m)} by at least one; "
                 f"{counts.get((), 0)} by none")  # fmt: skip
    for i, k in enumerate(K):
        a2.scatter(x, [i] * len(x), s=28, color=[COL[k] if k in c else "#E5E7EB" for c in order], zorder=3)
    for xi, c in zip(x, order):
        if len(c) > 1:
            idx = [K.index(k) for k in c]
            a2.plot([xi, xi], [min(idx), max(idx)], color=DARK, lw=1.5, zorder=2)
    a2.set_yticks(range(3), [LAB[k] for k in K])
    a2.set(ylim=(2.6, -0.6), xticks=[])
    for s in ["left", "bottom"]:
        a2.spines[s].set_visible(False)
    a2.tick_params(axis="y", length=0)
    save(fig, out / "overlap.png")
    name = lambda c: " + ".join(LAB[k] for k in c) if c else "none"  # noqa: E731
    table = pd.DataFrame([dict(solved_by=name(c), agents=len(c), tasks=int(counts[c]), share_pct=round(counts[c] / len(m) * 100, 1),
                               example=combo[combo == c].index[0]) for c in order])  # fmt: skip
    unsolved = link(d, combo[combo == ()].index).merge(
        d.tasks[["instance_id", "gold_lines", "gold_files", "fail_to_pass", "clarity"]], on="instance_id"
    )
    only = {k: int(counts.get((k,), 0)) for k in K}
    return dict(
        values=dict(
            n=len(m),
            all3=int(counts.get(tuple(K), 0)),
            oracle=int(m.any(axis=1).sum()),
            oracle_pct=round(m.any(axis=1).mean() * 100),
            n_none=int(counts.get((), 0)),
            only=only,
            best=LAB[m.sum().idxmax()],
            best_n=int(m.sum().max()),
            gain=int(m.any(axis=1).sum() - m.sum().max()),
        ),  # fmt: skip
        tables=dict(combinations=table, unsolved=unsolved),
    )


def mcnemar_tests(d: Data, out: Path) -> dict:
    m = resolved_matrix(d)
    rows = []
    for a, b in itertools.combinations(K, 2):
        only_a, only_b = int((m[a] & ~m[b]).sum()), int((~m[a] & m[b]).sum())
        both, neither = int((m[a] & m[b]).sum()), int((~m[a] & ~m[b]).sum())
        p = mcnemar([[neither, only_b], [only_a, both]], exact=True).pvalue
        rows.append(dict(agent_a=LAB[a], agent_b=LAB[b], only_a=only_a, only_b=only_b, both=both, neither=neither, p=p))
    table = pd.DataFrame(rows)
    table["p_holm"] = multipletests(table.p, method="holm")[1]
    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    for i, r in table.iterrows():
        a, b = [k for k in K if LAB[k] == r.agent_a][0], [k for k in K if LAB[k] == r.agent_b][0]
        ax.barh(i, -r.only_a, color=COL[a], height=0.55)
        ax.barh(i, r.only_b, color=COL[b], height=0.55)
        ax.text(-r.only_a - 2, i, f"only {SHORT[a]}: {r.only_a}", ha="right", va="center", fontsize=7)
        ax.text(
            r.only_b + 2, i, f"only {SHORT[b]}: {r.only_b}   (p = {r.p_holm:.1g})", ha="left", va="center", fontsize=7
        )
    lim = max(table.only_a.max(), table.only_b.max()) * 1.9
    ax.set(xlim=(-lim, lim), xlabel="Tasks solved by one agent of the pair but not the other")
    ax.axvline(0, color=DARK, lw=0.8)
    ax.set_yticks(range(len(table)), [f"{r.agent_a} vs {r.agent_b}" for r in table.itertuples()])
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{abs(v):g}"))
    ax.set_title("Every pair differs: the discordant tasks lean strongly one way (exact McNemar, Holm-corrected)")
    save(fig, out / "mcnemar.png")
    return dict(
        values=dict(rows=table.to_dict("records")),
        tables=dict(
            tests=table.assign(
                p=table.p.map(lambda v: float(f"{v:.3g}")), p_holm=table.p_holm.map(lambda v: float(f"{v:.3g}"))
            )
        ),
    )


def outcomes(d: Data, out: Path) -> dict:
    oc = pd.crosstab(d.runs.agent, d.runs.outcome).reindex(index=K, columns=list(OUTCOMES), fill_value=0)
    ami = d.runs[d.runs.agent == "ami"]
    exits = pd.crosstab(ami.exit, ami.outcome).reindex(columns=list(OUTCOMES), fill_value=0)
    exits = exits.loc[[e for e in ["completed", "max_turns", "no trajectory", "error"] if e in exits.index]]
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw=dict(wspace=0.5, width_ratios=[1.3, 1]))
    stacked_h(
        ax[0],
        [LAB[k] for k in K],
        {c: oc[c].values for c in OUTCOMES},
        OUTCOMES,
        total=len(d.tasks),
        fmt="{:.0f}",
        min_label=12,
    )
    ax[0].set_xlabel(f"Tasks (of {len(d.tasks)})")
    ax[0].legend(ncol=2, loc="lower left", bbox_to_anchor=(0, 1.02), handlelength=1)
    stacked_h(ax[1], [{"max_turns": "hit turn limit", "error": "run error"}.get(e, e) for e in exits.index],
              {c: exits[c].values for c in OUTCOMES}, OUTCOMES, total=exits.values.sum(axis=1).max() * 1.05, fmt="{:.0f}", min_label=8)  # fmt: skip
    ax[1].get_legend().remove()
    ax[1].set(xlabel="ami-agent tasks", title=f"ami-agent: {exits.loc['max_turns'].sum()} runs hit the turn limit")
    letters(ax, dx=-0.3)
    save(fig, out / "outcomes.png")
    res = {e: dict(total=int(exits.loc[e].sum()), resolved=int(exits.loc[e, "resolved"])) for e in exits.index}
    errors_resolved = int((ami.error_listed & ami.resolved).sum())
    return dict(
        values=dict(
            oc={LAB[k]: oc.loc[k].to_dict() for k in K}, exits=res, errors_resolved=errors_resolved, n=len(d.tasks)
        ),
        tables=dict(
            outcomes=oc.rename(index=LAB).rename_axis("agent").reset_index(),
            ami_exits=exits.rename_axis("ami_exit").reset_index(),
        ),
    )


def patches(d: Data, out: Path) -> dict:
    r = d.runs[d.runs.gold_passes & ~d.runs["empty"]]
    g = r.groupby("agent")
    gold = d.gold
    table = pd.DataFrame({
        "median patch lines": g.p_lines.median(), "median patch files": g.p_files.median(),
        "median size vs gold": g.size_ratio.median().round(2), "smaller than half of gold (%)": g.size_ratio.apply(lambda s: (s < 0.5).mean() * 100).round(1),
        "more than twice gold (%)": g.size_ratio.apply(lambda s: (s > 2).mean() * 100).round(1),
        "identical to gold (%)": g.identical.mean().mul(100).round(1), "≥ 90% same lines as gold (%)": g.gold_sim.apply(lambda s: (s >= 0.9).mean() * 100).round(1),
        "edits test files (%)": g.edits_tests.mean().mul(100).round(1),
    }).reindex(K)  # fmt: skip
    table.loc["gold"] = [gold.gold_lines.median(), gold.gold_files.median(), 1, 0, 0, 100, 100, 0]
    table.index = [LAB.get(i, "gold patch") for i in table.index]
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.9), gridspec_kw=dict(wspace=0.55, width_ratios=[1.5, 1, 1]))
    med = g.size_ratio.median()
    strip(
        ax[0],
        K,
        [r[r.agent == k].size_ratio for k in K],
        [COL[k] for k in K],
        [f"{SHORT[k]}\n{med[k]:.2f}×" for k in K],
    )
    ax[0].axhline(1, color=GREY, ls="--", lw=1)
    ax[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}×"))
    ax[0].set(ylabel="Patch size ÷ gold size", ylim=(0.002, 150), title="Size relative to the gold fix")
    ident, close = g.identical.mean().reindex(K) * 100, g.gold_sim.apply(lambda s: (s >= 0.9).mean()).reindex(K) * 100
    ax[1].bar(range(3), close, color=[COL[k] for k in K], alpha=0.4)
    ax[1].bar(range(3), ident, color=[COL[k] for k in K])
    for i, k in enumerate(K):
        ax[1].text(i, close[k] + 1.5, f"{ident[k]:.0f}% / {close[k]:.0f}%", ha="center", fontsize=7)
    ax[1].set_xticks(range(3), [SHORT[k] for k in K])
    ax[1].set(ylabel="Patches (%)", ylim=(0, max(close.max() * 1.5, 20)), title="Same lines as gold")
    ax[1].text(0.02, 0.98, "dark: identical\nlight: ≥ 90% overlap", transform=ax[1].transAxes, va="top", fontsize=7)
    te = g.edits_tests.mean().reindex(K) * 100
    ax[2].bar(range(3), te, color=[COL[k] for k in K])
    for i, v in enumerate(te):
        ax[2].text(i, v + 0.6, f"{v:.0f}%", ha="center", fontsize=7)
    ax[2].set_xticks(range(3), [SHORT[k] for k in K])
    ax[2].set(ylabel="Patches editing tests (%)", ylim=(0, max(te.max() * 1.25, 5)), title="Test files edited")
    letters(ax, dx=-0.3)
    save(fig, out / "patches.png")
    same = r[r.identical].merge(d.tasks[["instance_id", "link", "gold_lines"]], on="instance_id")
    by_repo = (
        same.groupby(["agent", "repo"])
        .size()
        .rename("identical_patches")
        .reset_index()
        .sort_values("identical_patches", ascending=False)
    )
    ex = same[same.agent == "tianxi"].nlargest(8, "gold_lines")[
        ["instance_id", "repo", "gold_lines", "resolved", "link"]
    ]
    return dict(
        values=dict(t={k: table.loc[LAB[k]].to_dict() for k in K}, gold_lines=gold.gold_lines.median()),
        tables=dict(patch_vs_gold=table.rename_axis("patches").reset_index(), identical_by_repository=by_repo.assign(agent=by_repo.agent.map(LAB)),
                    identical_examples=ex.rename(columns={"resolved": "TianxiCode_resolved"})),
    )  # fmt: skip


def localization(d: Data, out: Path) -> dict:
    r = d.runs[d.runs.gold_passes & ~d.runs["empty"] & d.runs.recall.notna()].copy()
    r["located"] = np.select([r.recall == 1, r.recall > 0], ["all gold files", "some gold files"], "no gold file")
    share = (
        pd.crosstab(r.agent, r.located, normalize="index").reindex(index=K, columns=list(LOCATED), fill_value=0) * 100
    )
    rate = r.groupby(["agent", "located"]).resolved.mean().unstack().reindex(index=K, columns=list(LOCATED)) * 100
    n = r.groupby(["agent", "located"]).size().unstack().reindex(index=K, columns=list(LOCATED)).fillna(0).astype(int)
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw=dict(wspace=0.45))
    stacked_h(ax[0], [LAB[k] for k in K], {c: share[c].values for c in LOCATED}, LOCATED)
    ax[0].set_xlabel("Patches (%)")
    x, w = np.arange(3), 0.26
    for j, k in enumerate(K):
        vals = rate.loc[k].fillna(0).values
        ax[1].bar(x + (j - 1) * w, vals, w, color=COL[k], label=LAB[k])
        for xi, (v, nn) in enumerate(zip(vals, n.loc[k].values)):
            ax[1].text(xi + (j - 1) * w, v + 1.5, f"n={nn}", ha="center", va="bottom", fontsize=7, rotation=90)
    ax[1].set_xticks(x, ["all gold files", "some", "none"])
    ax[1].set(
        ylabel="Resolved (%)",
        ylim=(0, 125),
        yticks=[0, 20, 40, 60, 80, 100],
        title="All gold files touched → higher success",
    )
    ax[1].legend(loc="upper right")
    letters(ax)
    save(fig, out / "localization.png")
    table = pd.DataFrame({"patches": r.groupby("agent").size(), "all gold files (%)": share["all gold files"], "some gold files (%)": share["some gold files"],
                          "no gold file (%)": share["no gold file"], "precision (%)": r.groupby("agent").precision.mean() * 100,
                          "resolved if all (%)": rate["all gold files"], "resolved if some (%)": rate["some gold files"],
                          "resolved if none (%)": rate["no gold file"]}).reindex(K).round(1)  # fmt: skip
    return dict(
        values=dict(
            t={k: table.loc[k].to_dict() for k in K},
            n_tasks=r.instance_id.nunique(),
            nopy=int((d.gold.gold_py.map(len) == 0).sum()),
            other_files=int((d.gold.gold_files > d.gold.gold_py.map(len)).sum()),
        ),
        tables=dict(localization=table.rename(index=LAB).rename_axis("agent").reset_index()),
    )


def effort(d: Data, out: Path) -> dict:
    r = d.runs
    g = r.groupby("agent")
    table = pd.DataFrame({"runs with a trajectory": g.steps.count(), "median steps": g.steps.median(), "max steps": g.steps.max(),
                          "median wall time (min)": g.wall.median() / 60, "median cost (USD)": g.cost.median(), "total cost (USD)": g.cost.sum(),
                          "resolved": g.resolved.sum()}).reindex(K)  # fmt: skip
    table["cost per resolved task (USD)"] = table["total cost (USD)"] / table.resolved
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw=dict(wspace=0.5, width_ratios=[1.4, 1]))
    strip(
        ax[0],
        K,
        [r[r.agent == k].steps for k in K],
        [COL[k] for k in K],
        [f"{SHORT[k]}\nmedian {table.loc[k, 'median steps']:g}" for k in K],
    )
    ax[0].axhline(STEP_LIMIT, color=COL["mini"], ls="--", lw=1)
    ax[0].text(-0.3, STEP_LIMIT * 0.82, f"mini step limit {STEP_LIMIT}", fontsize=7, color=COL["mini"])
    ax[0].set(ylabel="Steps per task (own count)", ylim=(1, 300), title="mini stops far below its limit")
    cpr = table["cost per resolved task (USD)"]
    ax[1].bar(range(3), cpr, color=[COL[k] for k in K])
    log_axis(ax[1])
    ax[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:g}"))
    for i, k in enumerate(K):
        ax[1].text(i, cpr[k] * 1.3, f"${cpr[k]:.2f}", ha="center", fontsize=7)
    ax[1].set_xticks(range(3), [SHORT[k] for k in K])
    ax[1].set(
        ylabel="Cost per resolved task (USD)",
        ylim=(cpr.min() / 3, cpr.max() * 6),
        title=f"Cost differs by {cpr.max() / cpr.min():,.0f}×",
    )
    letters(ax, dx=-0.25)
    save(fig, out / "effort.png")
    return dict(values=dict(t={k: table.loc[k].to_dict() for k in K}, ratio=round(cpr.max() / cpr.min())),
                tables=dict(effort_cost=table.round(3).rename(index=LAB).rename_axis("agent").reset_index()))  # fmt: skip


def effort_outcome(d: Data, out: Path) -> dict:
    r = d.runs.dropna(subset=["steps"])
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    pos, ticks, labels, rows = 0, [], [], []
    for k in K:
        a = r[r.agent == k]
        p = stats.mannwhitneyu(a[a.resolved].steps, a[~a.resolved].steps).pvalue
        for res, alpha, name in [(True, 0.55, "resolved"), (False, 0.2, "not resolved")]:
            s = a[a.resolved == res].steps
            ax.scatter(
                pos + np.random.default_rng(1).uniform(-0.18, 0.18, len(s)), s, s=5, color=COL[k], alpha=alpha, lw=0
            )
            ax.plot([pos - 0.25, pos + 0.25], [s.median()] * 2, color=DARK, lw=2.5)
            ax.text(pos + 0.28, s.median(), f"{s.median():g}", va="center", fontsize=7)
            ticks.append(pos)
            labels.append(name)
            pos += 1
        ax.text(pos - 1.5, 230, f"{LAB[k]}\np = {p:.1g}", ha="center", fontsize=7, color=COL[k])
        pos += 0.6
        rows.append(dict(agent=LAB[k], median_steps_resolved=a[a.resolved].steps.median(), median_steps_not_resolved=a[~a.resolved].steps.median(),
                         runs_resolved=int(a.resolved.sum()), runs_not_resolved=int((~a.resolved).sum()), mann_whitney_p=float(f"{p:.3g}")))  # fmt: skip
    ax.set_xticks(ticks, labels)
    log_axis(ax)
    ax.set(ylim=(2, 400), ylabel="Steps per task (own count)", title="Failed runs are longer, for every agent")
    save(fig, out / "effort_vs_outcome.png")
    table = pd.DataFrame(rows)
    return dict(
        values=dict(rows={r_["agent"]: r_ for r_ in table.to_dict("records")}), tables=dict(steps_by_outcome=table)
    )


def termination(d: Data, out: Path) -> dict:
    m = d.runs[d.runs.agent == "mini"]
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.5), gridspec_kw=dict(wspace=0.35))
    ax[0].hist(m.steps, bins=range(0, STEP_LIMIT + 5, 3), color=COL["mini"])
    ax[0].axvline(STEP_LIMIT, color=DARK, ls="--", lw=1)
    ax[0].text(STEP_LIMIT - 3, ax[0].get_ylim()[1] * 0.9, "step limit", ha="right", fontsize=7)
    ax[0].set(
        xlabel="Model calls per run", ylabel="Runs", title=f"Longest run used {m.steps.max():.0f} of {STEP_LIMIT} calls"
    )
    ax[1].hist(m.cost, bins=np.linspace(0, COST_LIMIT * 1.03, 42), color=COL["mini"])
    ax[1].axvline(COST_LIMIT, color=DARK, ls="--", lw=1)
    ax[1].text(COST_LIMIT * 0.97, ax[1].get_ylim()[1] * 0.9, "cost limit", ha="right", fontsize=7)
    ax[1].set(
        xlabel="Cost per run (USD)",
        ylabel="Runs",
        title=f"Most expensive run: \\${m.cost.max():.2f} of \\${COST_LIMIT:g}",
    )
    letters(ax)
    save(fig, out / "termination.png")
    exits = (
        pd.crosstab(d.runs.agent, d.runs.exit)
        .reindex(K)
        .fillna(0)
        .astype(int)
        .rename(index=LAB)
        .rename_axis("agent")
        .reset_index()
    )
    q = lambda s: dict(median=s.median(), p95=round(s.quantile(0.95), 3), max=round(s.max(), 3))  # noqa: E731
    usage = pd.DataFrame(
        [
            dict(measure="model calls", limit=STEP_LIMIT, **q(m.steps)),
            dict(measure="cost (USD)", limit=COST_LIMIT, **q(m.cost)),
        ]
    )
    return dict(
        values=dict(
            submitted=int((m.exit == "Submitted").sum()),
            n=len(m),
            steps=q(m.steps),
            cost=q(m.cost),
            step_limit=STEP_LIMIT,
            cost_limit=COST_LIMIT,
            exits={r_["agent"]: {k: v for k, v in r_.items() if k != "agent" and v} for r_ in exits.to_dict("records")},
        ),  # fmt: skip
        tables=dict(exit_reasons=exits, mini_usage_vs_limits=usage),
    )


def repositories(d: Data, out: Path) -> dict:
    r = d.runs[d.runs.gold_passes]
    size = d.gold.repo.value_counts()
    big = size[size >= 7].index
    h = r[r.repo.isin(big)].groupby(["repo", "agent"]).resolved.mean().unstack()[K] * 100
    h["n"] = size[h.index]
    h = h.sort_values("n", ascending=False)
    rest = r[~r.repo.isin(big)]
    h.loc["other repositories"] = list(rest.groupby("agent").resolved.mean()[K] * 100) + [rest.instance_id.nunique()]
    spread = (h[K].max(axis=1) - h[K].min(axis=1)).drop("other repositories")
    fig, ax = plt.subplots(figsize=(4.8, 3.6))
    heat(ax, h[K].values, [f"{i.split('/')[-1]} (n={int(n)})" for i, n in zip(h.index, h.n)], [SHORT[k] for k in K])
    ax.axhline(len(h) - 1.5, color="white", lw=2)
    top = spread.idxmax()
    ax.set_title(
        f"Largest gap: {top.split('/')[1]} ({', '.join(f'{SHORT[k]} {h.loc[top, k]:.0f}%' for k in K)})", pad=22
    )
    save(fig, out / "repositories.png")
    full = (
        r.groupby(["repo", "agent"])
        .resolved.mean()
        .unstack()[K]
        .mul(100)
        .round(1)
        .assign(tasks=size)
        .sort_values("tasks", ascending=False)
    )
    return dict(
        values=dict(
            h={i: {k: round(h.loc[i, k]) for k in K} | {"n": int(h.loc[i, "n"])} for i in h.index},
            top=top,
            n_big=len(big),
            chi={
                k: f"{stats.chi2_contingency(pd.crosstab(r[(r.agent == k) & r.repo.isin(big)].repo, r[(r.agent == k) & r.repo.isin(big)].resolved).values)[1]:.1g}"
                for k in K
            },
        ),  # fmt: skip
        tables=dict(
            large_repositories=h.round(1).rename(columns=LAB).rename_axis("repository").reset_index(),
            all_repositories=full.rename(columns=LAB).rename_axis("repository").reset_index(),
        ),
    )


def leaderboard(d: Data, out: Path) -> dict:
    board = d.leaderboard.merge(d.tasks[["instance_id", "gold_passes"]], on="instance_id")
    board["mini-swe-agent (ours)"] = board.instance_id.map(
        d.runs[d.runs.agent == "mini"].set_index("instance_id").resolved
    ).map({True: "resolved", False: "failed"})
    entries = [c for c in board.columns if c not in ("instance_id", "gold_passes")]
    rows = []
    for e in entries:
        s = board[e] == "resolved"
        lo, hi = wilson(int(s.sum()), len(s))
        rows.append(dict(entry=e, resolved=int(s.sum()), rate_pct=round(s.mean() * 100, 1), ci_low_pct=round(lo * 100, 1), ci_high_pct=round(hi * 100, 1),
                         rate_gold_passing_pct=round(s[board.gold_passes].mean() * 100, 1), empty=int((board[e] == "empty").sum())))  # fmt: skip
    table = pd.DataFrame(rows).sort_values("rate_pct")
    color = {
        "mini-swe-agent (ours)": COL["mini"],
        AGENTS["ami"].folder: COL["ami"],
        AGENTS["tianxi"].folder: COL["tianxi"],
    }
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    for i, r in enumerate(table.itertuples()):
        c = color.get(r.entry, GREY)
        ax.errorbar(
            r.rate_pct,
            i,
            xerr=[[r.rate_pct - r.ci_low_pct], [r.ci_high_pct - r.rate_pct]],
            fmt="o",
            color=c,
            ms=5,
            capsize=2,
            lw=1,
        )
        ax.scatter(r.rate_gold_passing_pct, i, s=26, facecolor="white", edgecolor=c, zorder=3)
        ax.text(r.ci_high_pct + 1.2, i, f"{r.rate_pct:.0f}%", va="center", fontsize=7)
    ax.set_yticks(range(len(table)), table.entry)
    ax.set(
        xlim=(table.ci_low_pct.min() - 5, table.ci_high_pct.max() + 8),
        xlabel="Tasks resolved (%)  ·  filled = all tasks, hollow = gold-passing tasks",
    )
    ours = table.set_index("entry").loc["mini-swe-agent (ours)", "rate_pct"]
    others = table[table.entry != "mini-swe-agent (ours)"].rate_pct
    ax.set_title(
        f"Our mini run sits {others.min() - ours:.0f}–{others.max() - ours:.0f} points below the leaderboard entries"
    )
    save(fig, out / "leaderboard.png")
    return dict(values=dict(rows=table.to_dict("records"), ours=ours, gap_min=round(others.min() - ours), gap_max=round(others.max() - ours)),
                tables=dict(leaderboard=table))  # fmt: skip


ANALYSES = {
    "2.1": resolve_rates, "2.2": overlap, "2.3": mcnemar_tests, "2.4": outcomes, "2.5": patches, "2.6": localization,
    "2.7": effort, "2.8": effort_outcome, "2.9": termination, "2.11": repositories, "2.12": leaderboard,
}  # fmt: skip
