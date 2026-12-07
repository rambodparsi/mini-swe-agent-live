"""One figure style for every analysis: open frame, 9/8/7 pt text ladder, agent colours fixed across figures, PNG at
200 dpi with a tight box. Helpers draw the recurring marks (jittered strips with a median tick, stacked bars, forest
plots, annotated heatmaps)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullFormatter  # noqa: E402

from minilab.tasks_agents.data import AGENTS, K  # noqa: E402

DARK, GREY, LIGHT, ALARM = "#374151", "#9CA3AF", "#D1D5DB", "#D97706"
RAMP4 = ["#1E3A8A", "#3B82F6", "#93C5FD", "#DBEAFE"]
COL = {k: a.color for k, a in AGENTS.items()}
LAB = {k: a.label for k, a in AGENTS.items()}
SHORT = {"mini": "mini", "ami": "ami", "tianxi": "Tianxi"}
PLAIN = FuncFormatter(lambda x, _: f"{x:g}")
RNG = np.random.default_rng(0)
plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlelocation": "left", "axes.titleweight": "regular", "xtick.direction": "out", "ytick.direction": "out",
    "savefig.dpi": 200, "savefig.bbox": "tight", "figure.dpi": 100,
})  # fmt: skip


def save(fig, path: Path) -> str:
    fig.savefig(path)
    plt.close(fig)
    return path.name


def letters(axes, dx: float = -0.18):
    for ax, letter in zip(axes, "abcdefgh"):
        ax.text(dx, 1.03, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")


def log_axis(ax, axis: str = "y"):
    getattr(ax, f"set_{axis}scale")("log")
    getattr(ax, f"{axis}axis").set_major_formatter(PLAIN)
    getattr(ax, f"{axis}axis").set_minor_formatter(NullFormatter())


def strip(ax, groups: list, values: list, colors: list, labels: list | None = None, log: bool = True, width=0.2):
    """Jittered points per group with a thick median tick; median printed under the group name."""
    for i, (v, c) in enumerate(zip(values, colors)):
        v = np.asarray(v, float)
        v = v[~np.isnan(v)]
        ax.scatter(i + RNG.uniform(-width, width, len(v)), v, s=5, color=c, alpha=0.35, lw=0)
        ax.plot([i - 0.27, i + 0.27], [np.median(v)] * 2, color=DARK, lw=2.5, zorder=3)
    ax.set_xticks(range(len(groups)), labels or groups)
    if log:
        log_axis(ax)


def stacked_h(ax, rows: list, parts: dict, colors: dict, total: float = 100, fmt="{:.0f}%", min_label=6):
    """Horizontal stacked bars; parts[name] is a list of values, one per row; values ≥ min_label are printed."""
    left = np.zeros(len(rows))
    for j, (name, vals) in enumerate(parts.items()):
        vals = np.asarray(vals, float)
        ax.barh(range(len(rows)), vals, left=left, color=colors[name], label=name, height=0.62)
        for i, (v, lo) in enumerate(zip(vals, left)):
            if v >= min_label:
                ink = "white" if j == 0 or colors[name] in (DARK, RAMP4[0], RAMP4[1]) else DARK
                ax.text(lo + v / 2, i, fmt.format(v), ha="center", va="center", fontsize=7, color=ink)
        left += vals
    ax.set_yticks(range(len(rows)), rows)
    ax.set_xlim(0, total)
    ax.invert_yaxis()
    ax.legend(ncol=len(parts), loc="lower left", bbox_to_anchor=(0, 1.0), handlelength=1, columnspacing=0.9)


def heat(ax, values, rows: list, cols: list, fmt=lambda v: f"{v:.0f}", vmax=100, cmap="Blues", colors=None):
    """Annotated heatmap; colors (same shape) sets the shading when it should differ from the printed values."""
    shade = values if colors is None else colors
    ax.imshow(shade, cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for i in range(len(rows)):
        for j in range(len(cols)):
            v = values[i][j]
            dark = shade[i][j] > 0.6 * vmax
            ax.text(j, i, fmt(v), ha="center", va="center", fontsize=7, color="white" if dark else DARK)
    ax.set_xticks(range(len(cols)), cols)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rows)), rows)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def forest(ax, table, terms: dict, value="OR", lo="lo", hi="hi", p="p", by="agent"):
    """Odds ratios with CIs per term (rows) and agent (offset points); filled marker = p < 0.05."""
    for j, k in enumerate(K):
        d = table[table[by] == k].set_index("term").loc[list(terms)]
        y = np.arange(len(terms)) + (j - 1) * 0.24
        ax.errorbar(
            d[value], y, xerr=[d[value] - d[lo], d[hi] - d[value]], fmt="none", ecolor=COL[k], capsize=1.5, lw=1
        )
        face = [COL[k] if q < 0.05 else "white" for q in d[p]]
        ax.scatter(d[value], y, s=18, facecolor=face, edgecolor=COL[k], zorder=3)
    ax.axvline(1, color=GREY, ls="--", lw=1)
    log_axis(ax, "x")
    ax.set_yticks(range(len(terms)), list(terms.values()))
    ax.invert_yaxis()
    agent_legend(ax, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3)


def agent_legend(ax, keys=K, **kw):
    handles = [Line2D([], [], color=COL[k], marker="o", ms=4) for k in keys]
    ax.legend(handles, [LAB[k] for k in keys], **kw)


def bar_labels(ax, xs, ys, fmt="{:.0f}", dy=1.5, **kw):
    for x, y in zip(xs, ys):
        ax.text(x, y + dy, fmt.format(y), ha="center", fontsize=7, **kw)
