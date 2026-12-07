"""Level 3: tasks × agents, on the gold-passing tasks. One function per analysis: draws its figures into `out` and
returns {"values": numbers quoted in the text, "tables": {name: DataFrame}}."""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.miscmodels.ordinal_model import OrderedModel

from minilab.tasks_agents.data import Data, K
from minilab.tasks_agents.plotting import (
    COL,
    DARK,
    GREY,
    LAB,
    LIGHT,
    SHORT,
    agent_legend,
    forest,
    heat,
    letters,
    log_axis,
    plt,
    save,
)  # fmt: skip

TERMS = {"log2_lines": "fix lines (×2)", "multi_file": "≥ 2 files", "log2_f2p": "F2P tests (×2)", "unclear": "clarity ≥ 1",
         "loc_named": "file named / in trace", "sol_full": "solution in issue", "feature": "feature request"}  # fmt: skip
FORMULA = "y ~ " + " + ".join(TERMS)
POOLED = "y ~ agent_c*log2_lines + agent_c*unclear + agent_c*multi_file + log2_f2p"
QUARTILES = ["Q1", "Q2", "Q3", "Q4"]
SOLUTION = ["exact_patch", "complete_nl", "partial", "none", "misleading"]


def prepare(d: Data) -> pd.DataFrame:
    j = d.joined.copy()
    j["y"] = j.resolved.astype(int)
    j["repo_id"] = j.repo.astype("category").cat.codes
    j["agent_c"] = pd.Categorical(j.agent, categories=K)
    q = pd.qcut(d.gold.gold_lines, 4)
    edges = [f"{int(np.ceil(i.left)) if n else 1}–{int(i.right)}" for n, i in enumerate(q.cat.categories)]
    j["quartile"] = pd.qcut(j.gold_lines, 4, labels=QUARTILES)
    j.attrs["edges"] = dict(zip(QUARTILES, edges))
    return j


def fit(df: pd.DataFrame, formula: str = FORMULA):
    """Logistic GLM with standard errors clustered by repository (Cameron & Miller 2015)."""
    return smf.glm(formula, df, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": df.repo_id})


def wald(result, term: str) -> tuple[float, float]:
    """Wald test that all agent × term interaction coefficients are 0 (the term's slope is the same for all agents)."""
    names = [n for n in result.params.index if n.startswith("agent_c") and n.endswith(":" + term)]
    test = result.wald_test(
        np.eye(len(result.params))[[list(result.params.index).index(n) for n in names]], scalar=True
    )
    return float(test.statistic), float(test.pvalue)


def odds_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for k in K:
        r = fit(df[df.agent == k])
        ci = r.conf_int()
        rows += [
            dict(
                agent=k,
                term=t,
                OR=np.exp(r.params[t]),
                lo=np.exp(ci.loc[t, 0]),
                hi=np.exp(ci.loc[t, 1]),
                p=r.pvalues[t],
            )
            for t in TERMS
        ]
    return pd.DataFrame(rows)


def success_by_feature(d: Data, out: Path) -> dict:
    j = prepare(d)
    j["files"] = pd.cut(j.gold_files, [0, 1, 3, 10**6], labels=["1", "2–3", "4+"])
    j["clar"] = pd.cut(j.clarity, [-1, 0, 1, 3], labels=["0", "1", "2–3"])
    j["desc"] = j.description_quality.map(
        {"repro": "repro", "partial_repro": "text", "nl_enough": "text", "insufficient": "too little"}
    )
    j["loc"] = j.location_file.map({"nl_exact": "named", "stack_trace": "named", "keywords": "keyword", "none": "none"})
    j["sol"] = j.solution_in_description.map(
        {"complete_nl": "full", "exact_patch": "full", "partial": "part", "none": "none", "misleading": "wrong"}
    )
    j["kind"] = j.type3.map({"bug fix": "bug", "feature request": "feature", "refactor/other": "other"})
    j["f2p"] = pd.cut(j.fail_to_pass, [0, 1, 3, 10**6], labels=["1", "2–3", "4+"])
    panels = {"Fix size (lines, quartile)": ("quartile", QUARTILES), "Fix files": ("files", ["1", "2–3", "4+"]),
              "Clarity (0 = clear)": ("clar", ["0", "1", "2–3"]), "Description quality": ("desc", ["repro", "text", "too little"]),
              "File location in issue": ("loc", ["named", "keyword", "none"]), "Solution in issue": ("sol", ["full", "part", "none", "wrong"]),
              "Task type": ("kind", ["bug", "feature", "other"]), "F2P tests": ("f2p", ["1", "2–3", "4+"])}  # fmt: skip
    rates, tests = [], []
    for title, (col, levels) in panels.items():
        for k in K:
            a = j[j.agent == k]
            ct = pd.crosstab(a[col], a.resolved).reindex(levels).fillna(0)
            ct = ct[ct.sum(axis=1) > 0]
            p = stats.fisher_exact(ct.values)[1] if ct.shape == (2, 2) else stats.chi2_contingency(ct.values)[1]
            tests.append(dict(feature=title, agent=k, p=p))
            for lvl in levels:
                rates.append(
                    dict(
                        feature=title,
                        bin=lvl,
                        agent=k,
                        tasks=int((a[col] == lvl).sum()),
                        resolved_pct=a[a[col] == lvl].resolved.mean() * 100,
                    )
                )
    rates, tests = pd.DataFrame(rates), pd.DataFrame(tests)
    fig, axs = plt.subplots(2, 4, figsize=(7.2, 4.6), sharey=True, gridspec_kw=dict(hspace=1.0, wspace=0.12))
    for ax, (title, (_, levels)) in zip(axs.flat, panels.items()):
        sub = rates[rates.feature == title]
        for k in K:
            ax.plot(range(len(levels)), sub[sub.agent == k].resolved_pct.values, "-o", color=COL[k], ms=3.5, lw=1.3)
        p = tests[tests.feature == title].set_index("agent").p
        ax.set_title(title, fontsize=8, pad=12)
        ax.text(
            0.5,
            1.0,
            "  ".join("*" if p[k] < 0.05 else "·" for k in K),
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=7,
        )
        n = sub[sub.agent == K[0]].tasks.values
        ax.set_xticks(range(len(levels)), [f"{lvl}\n{c}" for lvl, c in zip(levels, n)], fontsize=7)
        ax.set(xlim=(-0.4, len(levels) - 0.6), ylim=(0, 100))
    for ax in axs[:, 0]:
        ax.set_ylabel("Resolved (%)")
    agent_legend(axs[0, 0], loc="upper center", bbox_to_anchor=(2.2, 1.55), ncol=3)
    fig.text(
        0.5,
        -0.05,
        "Under each title, in legend order: * = p < 0.05, · = not significant.  Number under each bin = tasks.",
        ha="center",
        fontsize=7,
    )
    save(fig, out / "success_by_feature.png")
    wide = (
        rates.pivot_table(index=["feature", "bin", "tasks"], columns="agent", values="resolved_pct", sort=False)[K]
        .round(1)
        .rename(columns=LAB)
        .reset_index()
    )
    ptab = tests.pivot(index="feature", columns="agent", values="p")[K].rename(columns=LAB).reset_index()
    q = rates[rates.feature == "Fix size (lines, quartile)"].set_index(["agent", "bin"]).resolved_pct
    sig = {k: [f for f in panels if tests.set_index(["feature", "agent"]).p[(f, k)] < 0.05] for k in K}
    return dict(
        values=dict(
            edges=j.attrs["edges"],
            q={k: {b: round(q[(k, b)]) for b in QUARTILES} for k in K},
            sig=sig,
            n=j.instance_id.nunique(),
            clar={
                k: {
                    b: round(v)
                    for b, v in rates[(rates.feature == "Clarity (0 = clear)") & (rates.agent == k)]
                    .set_index("bin")
                    .resolved_pct.items()
                }
                for k in K
            },
            f2p={
                k: {
                    b: round(v)
                    for b, v in rates[(rates.feature == "F2P tests") & (rates.agent == k)]
                    .set_index("bin")
                    .resolved_pct.items()
                }
                for k in K
            },
        ),  # fmt: skip
        tables=dict(
            success_rates=wide,
            p_values=ptab.assign(**{LAB[k]: ptab[LAB[k]].map(lambda v: float(f"{v:.3g}")) for k in K}),
        ),
    )


def logistic(d: Data, out: Path) -> dict:
    j = prepare(d)
    table = odds_table(j)
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    forest(ax, table, TERMS)
    ax.set_xticks([0.2, 0.5, 1, 2, 5, 10])
    ax.set(xlabel="Odds ratio for success (95% CI, repo-clustered)  ·  filled = p < 0.05")
    ax.set_title("What lowers each agent's odds once the other features are held fixed", pad=18)
    save(fig, out / "odds_ratios.png")
    v = {
        k: {
            t: dict(OR=round(r.OR, 2), lo=round(r.lo, 2), hi=round(r.hi, 2), p=f"{r.p:.2g}")
            for t, r in table[table.agent == k].set_index("term").iterrows()
        }
        for k in K
    }
    wide = table.assign(
        cell=table.apply(lambda r: f"{r.OR:.2f} ({r.lo:.2f}–{r.hi:.2f})" + (" *" if r.p < 0.05 else ""), axis=1)
    )
    wide = (
        wide.pivot(index="term", columns="agent", values="cell")
        .loc[list(TERMS), K]
        .rename(index=TERMS, columns=LAB)
        .rename_axis("term")
        .reset_index()
    )
    return dict(values=dict(v=v, n=j.instance_id.nunique()),
                tables=dict(odds_ratios=wide, coefficients=table.assign(agent=table.agent.map(LAB), term=table.term.map(TERMS)).round(4)))  # fmt: skip


def interaction(d: Data, out: Path) -> dict:
    j = prepare(d)
    r = fit(j, POOLED)
    tests = {t: wald(r, t) for t in ["log2_lines", "unclear", "multi_file"]}
    xs = np.linspace(0, np.log2(j.gold_lines.max()), 80)
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    ends, preds = {}, {}
    for k in K:
        grid = pd.DataFrame(dict(agent_c=pd.Categorical([k] * len(xs), categories=K), log2_lines=xs, unclear=j.unclear.mean(),
                                 multi_file=j.multi_file.mean(), log2_f2p=j.log2_f2p.mean()))  # fmt: skip
        pr = r.get_prediction(grid).summary_frame()
        preds[k] = pr["mean"].values * 100
        ends[k] = preds[k][-1]
        ax.plot(2**xs, preds[k], color=COL[k], lw=1.8)
        ax.fill_between(2**xs, pr.mean_ci_lower * 100, pr.mean_ci_upper * 100, color=COL[k], alpha=0.12, lw=0)
        obs = j[j.agent == k].groupby("quartile", observed=True).agg(x=("gold_lines", "median"), y=("resolved", "mean"))
        ax.scatter(obs.x, obs.y * 100, s=22, color=COL[k], edgecolor="white", zorder=3)
    order = sorted(K, key=lambda k: ends[k])
    for i, k in enumerate(order):
        ax.text(2 ** xs[-1] * 1.12, ends[k] + (i - 1) * 4, LAB[k], color=COL[k], va="center", fontsize=8)
    log_axis(ax, "x")
    ax.set(ylim=(0, 100), xlabel="Gold fix size (changed lines, log scale)", ylabel="Resolved (%)")
    st, p = tests["log2_lines"]
    ax.text(
        0.02,
        0.05,
        f"agent × fix-size interaction: Wald χ²(2) = {st:.1f}, p = {p:.1g}",
        transform=ax.transAxes,
        fontsize=7,
    )
    ax.set_title(f"{LAB[order[0]]}'s success falls fastest as fixes grow")
    save(fig, out / "interaction.png")
    at = lambda lines: {k: round(float(np.interp(np.log2(lines), xs, preds[k]))) for k in K}  # noqa: E731
    coef = (
        pd.DataFrame(dict(coef=r.params, se=r.bse, z=r.tvalues, p=r.pvalues)).round(4).rename_axis("term").reset_index()
    )
    wt = pd.DataFrame(
        [dict(interaction=f"agent × {t}", chi2=round(s, 2), df=2, p=float(f"{q:.3g}")) for t, (s, q) in tests.items()]
    )
    return dict(
        values=dict(
            tests={t: dict(chi2=round(s, 1), p=f"{q:.1g}") for t, (s, q) in tests.items()},
            at1=at(1),
            at10=at(10),
            at100=at(100),
            at500=at(500),
            fastest=LAB[order[0]],
        ),  # fmt: skip
        tables=dict(interaction_tests=wt, coefficients=coef),
    )


def typology_agents(d: Data, out: Path) -> dict:
    j = prepare(d)
    kinds = [
        "well specified / small fix",
        "under-specified / small fix",
        "well specified / large fix",
        "under-specified / large fix",
    ]
    t = j.groupby(["typology", "agent"]).resolved.mean().unstack().loc[kinds, K] * 100
    n = j[j.agent == K[0]].typology.value_counts()[kinds]
    fig, ax = plt.subplots(figsize=(5.4, 2.6))
    heat(ax, t.values, [f"{k} (n={n[k]})" for k in kinds], [LAB[k] for k in K], fmt=lambda v: f"{v:.0f}%")
    ax.set_title("Large fixes split the agents; specification matters less", pad=20)
    save(fig, out / "typology_agents.png")
    spec_gap = {
        k: round(max(abs(t.loc[kinds[0], k] - t.loc[kinds[1], k]), abs(t.loc[kinds[2], k] - t.loc[kinds[3], k])))
        for k in K
    }
    table = t.round(1).rename(columns=LAB).assign(tasks=n).rename_axis("kind of task").reset_index()
    return dict(
        values=dict(
            t={kind: {k: round(t.loc[kind, k]) for k in K} for kind in kinds}, n=n.to_dict(), spec_gap=spec_gap
        ),
        tables=dict(typology=table),
    )


def shared_difficulty(d: Data, out: Path) -> dict:
    j = prepare(d)
    solved = j.pivot(index="instance_id", columns="agent", values="resolved").sum(axis=1).rename("agents_solving")
    s = d.gold.merge(solved.reset_index(), on="instance_id")
    prof = s.groupby("agents_solving").agg(tasks=("instance_id", "size"), median_fix_lines=("gold_lines", "median"), multi_file_pct=("multi_file", lambda x: x.mean() * 100),
                                           unclear_pct=("unclear", lambda x: x.mean() * 100), median_f2p=("fail_to_pass", "median"),
                                           feature_pct=("feature", lambda x: x.mean() * 100), solution_in_issue_pct=("sol_full", lambda x: x.mean() * 100)).round(1)  # fmt: skip
    om = OrderedModel(s.agents_solving, s[list(TERMS)].astype(float), distr="logit").fit(method="bfgs", disp=False)
    ci = om.conf_int()
    oms = pd.DataFrame(dict(OR=np.exp(om.params), lo=np.exp(ci[0]), hi=np.exp(ci[1]), p=om.pvalues)).loc[list(TERMS)]
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw=dict(wspace=0.75, width_ratios=[1, 1.2]))
    for g in range(4):
        v = s[s.agents_solving == g].gold_lines
        ax[0].scatter(g + np.random.default_rng(2).uniform(-0.2, 0.2, len(v)), v, s=5, color=DARK, alpha=0.35, lw=0)
        ax[0].plot([g - 0.27, g + 0.27], [v.median()] * 2, color="#2563EB", lw=2.5)
        ax[0].text(g + 0.3, v.median() * 1.25, f"{v.median():g}", fontsize=7, color="#2563EB")
    log_axis(ax[0])
    ax[0].set_xticks(range(4), [f"{g}\n(n={int(prof.tasks.get(g, 0))})" for g in range(4)])
    ax[0].set(
        xlabel="Agents that solved the task", ylabel="Gold fix size (lines)", title="Tasks nobody solves need big fixes"
    )
    y = np.arange(len(TERMS))
    ax[1].errorbar(oms.OR, y, xerr=[oms.OR - oms.lo, oms.hi - oms.OR], fmt="none", ecolor=DARK, capsize=1.5, lw=1)
    ax[1].scatter(oms.OR, y, s=20, facecolor=[DARK if p < 0.05 else "white" for p in oms.p], edgecolor=DARK, zorder=3)
    ax[1].axvline(1, color=GREY, ls="--", lw=1)
    log_axis(ax[1], "x")
    ax[1].set_xticks([0.25, 0.5, 1, 2, 4])
    ax[1].set_yticks(y, list(TERMS.values()))
    ax[1].invert_yaxis()
    ax[1].set(
        xlabel="Odds ratio (more agents solve)  ·  filled = p < 0.05",
        title="Size and tests hurt; a solution in the issue helps",
    )
    letters(ax, dx=-0.3)
    save(fig, out / "shared_difficulty.png")
    none = s[s.agents_solving == 0][
        ["instance_id", "repo", "gold_lines", "gold_files", "fail_to_pass", "clarity", "task_type", "link"]
    ]
    v = {t: dict(OR=round(r.OR, 2), lo=round(r.lo, 2), hi=round(r.hi, 2), p=f"{r.p:.2g}") for t, r in oms.iterrows()}
    return dict(
        values=dict(prof={int(g): r for g, r in prof.to_dict("index").items()}, v=v),
        tables=dict(profile_by_agents_solving=prof.reset_index(), ordinal_model=oms.round(4).rename(index=TERMS).rename_axis("term").reset_index(),
                    solved_by_none=none.sort_values("gold_lines", ascending=False)),
    )  # fmt: skip


def effort_scaling(d: Data, out: Path) -> dict:
    j = prepare(d).dropna(subset=["steps"])
    rows = []
    for k in K:
        a = j[j.agent == k]
        rho, p = stats.spearmanr(a.gold_lines, a.steps)
        r = smf.ols("np.log2(steps) ~ log2_lines", a).fit(cov_type="cluster", cov_kwds={"groups": a.repo_id})
        med = a.groupby("quartile", observed=True).steps.median()
        rows.append(dict(agent=k, spearman_rho=round(rho, 3), spearman_p=float(f"{p:.3g}"), slope=r.params.log2_lines, slope_lo=r.conf_int().loc["log2_lines", 0],
                         slope_hi=r.conf_int().loc["log2_lines", 1], **{f"median_steps_{q}": med[q] for q in QUARTILES}, Q4_over_Q1=med.Q4 / med.Q1))  # fmt: skip
    t = pd.DataFrame(rows).set_index("agent")
    edges = prepare(d).attrs["edges"]
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw=dict(wspace=0.5, width_ratios=[1.4, 1]))
    ys = {k: np.array([t.loc[k, f"median_steps_{q}"] for q in QUARTILES]) for k in K}
    order = sorted(K, key=lambda k: ys[k][-1] / ys[k][0])
    for i, k in enumerate(order):
        ax[0].plot(range(4), ys[k] / ys[k][0], "-o", color=COL[k], ms=4, lw=1.6)
        ax[0].text(
            3.12,
            ys[k][-1] / ys[k][0] + (i - 1) * 0.09,
            f"{LAB[k]}: {ys[k][0]:g} → {ys[k][-1]:g}",
            color=COL[k],
            va="center",
            fontsize=7,
        )
    ax[0].set_xticks(range(4), [f"{q}\n{edges[q]}" for q in QUARTILES])
    ax[0].axhline(1, color=GREY, lw=0.8, ls=":")
    ax[0].set(xlim=(-0.2, 5.3), xlabel="Gold fix size quartile (lines)", ylabel="Median steps ÷ Q1 median",
              title=f"{LAB[order[0]]}'s effort barely grows with task size")  # fmt: skip
    ax[1].errorbar(
        t.loc[K, "slope"],
        range(3),
        xerr=[t.loc[K, "slope"] - t.loc[K, "slope_lo"], t.loc[K, "slope_hi"] - t.loc[K, "slope"]],
        fmt="none",
        ecolor=DARK,
        capsize=2,
        lw=1,
    )
    ax[1].scatter(t.loc[K, "slope"], range(3), color=[COL[k] for k in K], s=30, zorder=3)
    ax[1].axvline(0, color=GREY, ls="--", lw=1)
    ax[1].set_yticks(range(3), [SHORT[k] for k in K])
    ax[1].invert_yaxis()
    ax[1].set(xlabel="log steps per log fix size (95% CI)", title="Effort–size slope")
    letters(ax)
    save(fig, out / "effort_scaling.png")
    return dict(values=dict(t={k: {c: (round(v, 3) if isinstance(v, float) else v) for c, v in t.loc[k].items()} for k in K}, edges=edges, flattest=LAB[order[0]]),
                tables=dict(effort_scaling=t.round(3).rename(index=LAB).rename_axis("agent").reset_index()))  # fmt: skip


def localization_vs_issue(d: Data, out: Path) -> dict:
    j = prepare(d)
    j = j[~j["empty"] & j.recall.notna()].copy()
    j["all_gold"] = j.recall == 1
    j["n_gold"] = pd.cut(j.gold_py.map(len), [0, 1, 2, 3, 10**6], labels=["1", "2", "3", "4+"])
    by_n = j.groupby(["n_gold", "agent"], observed=True).all_gold.mean().unstack()[K] * 100
    n_n = j[j.agent == K[0]].groupby("n_gold", observed=True).size()
    by_named = j.groupby(["mentions_gold_file", "agent"]).all_gold.mean().unstack()[K] * 100
    n_named = j[j.agent == K[0]].groupby("mentions_gold_file").size()
    pf = {
        k: stats.fisher_exact(pd.crosstab(j[j.agent == k].mentions_gold_file, j[j.agent == k].all_gold).values)[1]
        for k in K
    }
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8), gridspec_kw=dict(wspace=0.35, width_ratios=[1.3, 1]))
    for k in K:
        ax[0].plot(range(len(by_n)), by_n[k].values, "-o", color=COL[k], ms=4, lw=1.5)
    ax[0].set_xticks(range(len(by_n)), [f"{c}\n(n={n_n[c]})" for c in by_n.index])
    ax[0].set(ylim=(0, 105), xlabel="Python files changed by the gold patch", ylabel="Patches touching all gold files (%)",
              title="Localization collapses on multi-file fixes")  # fmt: skip
    agent_legend(ax[0], loc="lower left")
    w = 0.26
    for i, k in enumerate(K):
        ax[1].bar(np.arange(2) + (i - 1) * w, by_named[k].values, w, color=COL[k])
    ax[1].set_xticks([0, 1], [f"not named\n(n={n_named[False]})", f"named\n(n={n_named[True]})"])
    ax[1].set(
        ylim=(0, 115),
        yticks=[0, 20, 40, 60, 80, 100],
        ylabel="Touching all gold files (%)",
        title="Naming the file barely helps",
    )
    ax[1].text(
        0.02,
        0.99,
        "Fisher p: " + ", ".join(f"{SHORT[k]} {pf[k]:.2f}" for k in K),
        transform=ax[1].transAxes,
        fontsize=7,
        va="top",
    )
    letters(ax)
    save(fig, out / "localization_vs_issue.png")
    t1 = by_n.round(1).rename(columns=LAB).assign(tasks=n_n).rename_axis("gold Python files").reset_index()
    t2 = (
        by_named.round(1).rename(columns=LAB).assign(tasks=n_named).rename_axis("issue names a gold file").reset_index()
    )
    return dict(
        values=dict(
            by_n={str(i): {k: round(by_n.loc[i, k]) for k in K} for i in by_n.index},
            n_n={str(i): int(v) for i, v in n_n.items()},
            named={
                k: dict(no=round(by_named.loc[False, k]), yes=round(by_named.loc[True, k]), p=f"{pf[k]:.2f}") for k in K
            },
        ),  # fmt: skip
        tables=dict(by_number_of_files=t1, by_file_named=t2),
    )


def solution_in_issue(d: Data, out: Path) -> dict:
    j = prepare(d)
    g = j.groupby(["solution_in_description", "agent"])
    res = g.resolved.mean().unstack().reindex(SOLUTION)[K] * 100
    close = g.gold_sim.apply(lambda s: (s >= 0.9).mean()).unstack().reindex(SOLUTION)[K] * 100
    n = j[j.agent == K[0]].solution_in_description.value_counts().reindex(SOLUTION).fillna(0).astype(int)
    labels = ["exact\npatch", "complete\nin words", "partial", "none", "mis-\nleading"]
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw=dict(wspace=0.3), sharey=True)
    for k in K:
        ax[0].plot(range(5), res[k].values, "-o", color=COL[k], ms=4, lw=1.4)
        ax[1].plot(range(5), close[k].values, "-o", color=COL[k], ms=4, lw=1.4)
    for a in ax:
        a.set_xticks(range(5), [f"{lbl}\n(n={c})" for lbl, c in zip(labels, n)], fontsize=7)
        a.set_ylim(0, 105)
    ax[0].set(ylabel="Tasks (%)", title="Resolved")
    ax[1].set_title("Patch ≥ 90% identical to gold")
    agent_legend(ax[0], loc="lower left")
    letters(ax)
    save(fig, out / "solution_in_issue.png")
    table = pd.concat(
        [
            res.round(1).rename(columns=lambda k: f"{LAB[k]} resolved (%)"),
            close.round(1).rename(columns=lambda k: f"{LAB[k]} ≥90% same as gold (%)"),
        ],
        axis=1,
    )
    examples = (
        j[(j.agent == "tianxi") & (j.solution_in_description == "none") & j.identical]
        .drop_duplicates("instance_id")
        .nlargest(6, "gold_lines")
    )
    return dict(
        values=dict(
            res={s: {k: round(res.loc[s, k]) for k in K} for s in SOLUTION},
            close={s: {k: round(close.loc[s, k]) for k in K} for s in SOLUTION},
            n=n.to_dict(),
        ),  # fmt: skip
        tables=dict(
            by_solution_label=table.assign(tasks=n).rename_axis("solution in issue").reset_index(),
            tianxi_identical_without_solution=examples[["instance_id", "repo", "gold_lines", "resolved", "link"]],
        ),
    )


def failure_types(d: Data, out: Path) -> dict:
    j = prepare(d)
    f = j[~j.resolved & ~j["empty"] & j.recall.notna()].copy()
    f["type"] = np.where(f.recall == 1, "all gold files, wrong fix", "missed ≥ 1 gold file")
    share = f.groupby(["agent", "quartile"], observed=True).type.value_counts(normalize=True).unstack().fillna(0) * 100
    n = f.groupby(["agent", "quartile"], observed=True).size()
    edges = j.attrs["edges"]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.7), sharey=True, gridspec_kw=dict(wspace=0.12))
    for ax, k in zip(axs, K):
        s = share.loc[k].reindex(QUARTILES).fillna(0)
        ax.bar(range(4), s["missed ≥ 1 gold file"], color="#D97706", label="missed ≥ 1 gold file")
        ax.bar(
            range(4),
            s["all gold files, wrong fix"],
            bottom=s["missed ≥ 1 gold file"],
            color=LIGHT,
            label="all gold files, wrong fix",
        )
        for i, q in enumerate(QUARTILES):
            ax.text(i, 102, str(n.get((k, q), 0)), ha="center", fontsize=7)
        ax.set_xticks(range(4), QUARTILES)
        ax.set_ylim(0, 110)
        ax.set_title(LAB[k], color=COL[k], pad=12)
    axs[0].set_ylabel("Failed patches (%)")
    axs[1].set_xlabel("Gold fix size quartile")
    axs[0].legend(loc="lower left", bbox_to_anchor=(0, 1.12), ncol=2)
    save(fig, out / "failure_types.png")
    overall = f.groupby("agent").type.value_counts(normalize=True).unstack().reindex(K) * 100
    examples = f[(f.agent == "mini") & (f.quartile == "Q4") & (f.recall < 1)].nlargest(8, "gold_lines")
    examples = examples.assign(
        gold_python_files=examples.gold_py.map(len), files_touched_pct=(examples.recall * 100).round()
    )
    table = (
        share.round(1)
        .assign(failures=n)
        .reset_index()
        .assign(agent=lambda x: x.agent.map(LAB), lines=lambda x: x.quartile.map(edges))
    )
    return dict(
        values=dict(
            miss={
                k: {q: round(share.loc[(k, q), "missed ≥ 1 gold file"]) for q in QUARTILES if (k, q) in share.index}
                for k in K
            },
            overall={k: round(overall.loc[k, "missed ≥ 1 gold file"]) for k in K},
            edges=edges,
        ),  # fmt: skip
        tables=dict(
            failure_types=table,
            mini_large_missed_files=examples[
                ["instance_id", "repo", "gold_lines", "gold_python_files", "files_touched_pct", "link"]
            ],
        ),
    )


def creation_date(d: Data, out: Path) -> dict:
    j = prepare(d)
    monthly = j.groupby(["month", "agent"]).resolved.mean().unstack()[K] * 100
    n = j[j.agent == K[0]].month.value_counts().sort_index()
    ors = {}
    for k in K:
        r = fit(j[j.agent == k], "y ~ days + log2_lines + log2_f2p")
        ors[k] = dict(OR=round(float(np.exp(r.params.days * 30)), 3), lo=round(float(np.exp(r.conf_int().loc["days", 0] * 30)), 3),
                      hi=round(float(np.exp(r.conf_int().loc["days", 1] * 30)), 3), p=round(float(r.pvalues.days), 3))  # fmt: skip
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    for i, k in enumerate(K):
        ax.plot(range(len(monthly)), monthly[k].values, "-o", color=COL[k], ms=4, lw=1.4)
        ax.text(
            len(monthly) - 0.85,
            monthly[k].values[-1] + (i - 1) * 7,
            f"{LAB[k]}  OR/30 d = {ors[k]['OR']:.2f} (p = {ors[k]['p']:.2f})",
            color=COL[k],
            va="center",
            fontsize=7,
        )
    ax.set_xticks(range(len(monthly)), [f"{pd.Period(m).strftime('%b %y')}\n(n={n[m]})" for m in monthly.index])
    ax.set(
        xlim=(-0.3, len(monthly) + 2.2),
        ylim=(0, 100),
        ylabel="Resolved (%)",
        title="No trend with issue date in this window",
    )
    save(fig, out / "date.png")
    return dict(values=dict(ors={LAB[k]: v for k, v in ors.items()}, first=monthly.index[0], last=monthly.index[-1]),
                tables=dict(monthly=monthly.round(1).rename(columns=LAB).assign(tasks=n).rename_axis("month").reset_index(),
                            date_effect=pd.DataFrame([dict(agent=LAB[k], **v) for k, v in ors.items()]).rename(columns={"OR": "OR_per_30_days"})))  # fmt: skip


def robustness(d: Data, out: Path) -> dict:
    full = prepare(Data(d.tasks.assign(gold_passes=True), d.runs.assign(gold_passes=True), d.leaderboard))
    base = prepare(d)
    big = d.gold.repo.value_counts()
    big = big[big >= 7].index

    def effects(df):
        o = odds_table(df).set_index(["agent", "term"])
        return {k: o.loc[(k, "log2_lines")] for k in K}, wald(fit(df, POOLED), "log2_lines")[1]

    variants = {"main: gold-passing tasks": base, "without conan and cfn-lint": base[~base.repo.isin(["conan-io/conan", "aws-cloudformation/cfn-lint"])],
                "all tasks (gold failures included)": full}  # fmt: skip
    rows = []
    for name, df in variants.items():
        e, p = effects(df)
        rows.append(
            dict(
                variant=name,
                tasks=df.instance_id.nunique(),
                interaction_p=p,
                **{f"{k}_{c}": e[k][c] for k in K for c in ["OR", "lo", "hi"]},
            )
        )
    loo = [effects(base[base.repo != r]) for r in big]
    rows.append(dict(variant=f"leave one repository out ({len(big)} fits, min–max)", tasks=None, interaction_p=max(p for _, p in loo),
                     **{f"{k}_{c}": f([e[k].OR for e, _ in loo]) for k in K for c, f in [("OR", np.median), ("lo", min), ("hi", max)]}))  # fmt: skip
    t = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    for i, r in t.iterrows():
        for jj, k in enumerate(K):
            y = i + (jj - 1) * 0.22
            ax.errorbar(
                r[f"{k}_OR"],
                y,
                xerr=[[r[f"{k}_OR"] - r[f"{k}_lo"]], [r[f"{k}_hi"] - r[f"{k}_OR"]]],
                fmt="o",
                color=COL[k],
                ms=4,
                capsize=1.5,
                lw=1,
            )
    ax.axvline(1, color=GREY, ls="--", lw=1)
    ax.set_yticks(range(len(t)), [f"{v}\ninteraction p = {p:.1g}" for v, p in zip(t.variant, t.interaction_p)])
    ax.invert_yaxis()
    ax.set(xlabel="Odds ratio for success per doubling of fix size")
    agent_legend(ax, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3)
    ax.set_title("The fix-size effect and the agent difference hold in every variant", pad=16)
    save(fig, out / "robustness.png")
    show = t.copy()
    for k in K:
        show[LAB[k]] = show.apply(lambda r, k=k: f"{r[f'{k}_OR']:.2f} ({r[f'{k}_lo']:.2f}–{r[f'{k}_hi']:.2f})", axis=1)
    show["interaction p"] = show.interaction_p.map(lambda v: f"{v:.1g}")
    rng = {k: (round(t[f"{k}_OR"].min(), 2), round(t[f"{k}_OR"].max(), 2)) for k in K}
    return dict(
        values=dict(rng=rng, pmax=f"{t.interaction_p.max():.1g}", n_big=len(big)),
        tables=dict(robustness=show[["variant", "tasks"] + [LAB[k] for k in K] + ["interaction p"]], raw=t.round(4)),
    )


def prediction(d: Data, out: Path) -> dict:
    j = prepare(d)
    auc, curves, coefs = {}, {}, []
    for k in K:
        a = j[j.agent == k]
        x, y = a[list(TERMS)].astype(float).values, a.y.values
        model = make_pipeline(StandardScaler(), LogisticRegression())
        scores = []
        for seed in range(20):
            p = cross_val_predict(
                model, x, y, cv=StratifiedKFold(5, shuffle=True, random_state=seed), method="predict_proba"
            )[:, 1]
            scores.append(roc_auc_score(y, p))
            if seed == 0:
                curves[k] = roc_curve(y, p)
        auc[k] = dict(
            auc=round(np.mean(scores), 3),
            low=round(np.percentile(scores, 2.5), 3),
            high=round(np.percentile(scores, 97.5), 3),
        )
        fitted = model.fit(x, y)[-1].coef_[0]
        coefs += [dict(agent=LAB[k], feature=TERMS[t], standardised_coef=round(c, 3)) for t, c in zip(TERMS, fitted)]
    fig, ax = plt.subplots(figsize=(3.6, 3.9))
    for k in K:
        fpr, tpr, _ = curves[k]
        ax.plot(
            fpr,
            tpr,
            color=COL[k],
            lw=1.6,
            label=f"{LAB[k]}  AUC {auc[k]['auc']:.2f} ({auc[k]['low']:.2f}–{auc[k]['high']:.2f})",
        )
    ax.plot([0, 1], [0, 1], color=GREY, ls="--", lw=1)
    ax.set(xlabel="False positive rate", ylabel="True positive rate", aspect="equal")
    best, worst = max(K, key=lambda k: auc[k]["auc"]), min(K, key=lambda k: auc[k]["auc"])
    ax.set_title(f"Task features predict {SHORT[best]}'s\nsuccess best, {SHORT[worst]}'s least")
    ax.legend(loc="upper left", bbox_to_anchor=(-0.05, -0.2))
    save(fig, out / "prediction.png")
    return dict(
        values=dict(auc={LAB[k]: v for k, v in auc.items()}, best=LAB[best], worst=LAB[worst]),
        tables=dict(
            auc=pd.DataFrame([dict(agent=LAB[k], **v) for k, v in auc.items()]), coefficients=pd.DataFrame(coefs)
        ),
    )


ANALYSES = {
    "3.1": success_by_feature, "3.2": logistic, "3.3": interaction, "3.4": typology_agents, "3.5": shared_difficulty,
    "3.6": effort_scaling, "3.7": localization_vs_issue, "3.8": solution_in_issue, "3.9": failure_types,
    "3.10": creation_date, "3.11": robustness, "3.12": prediction,
}  # fmt: skip
