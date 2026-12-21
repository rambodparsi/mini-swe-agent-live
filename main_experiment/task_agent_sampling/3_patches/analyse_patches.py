"""Part 3 of task_agent_sampling: which patches are identical, by static comparison of the diff text.

For each of the 274 tasks, the pairs gold x mini, gold x ami and mini x ami are compared after removing more and
more noise; a pair's level is the first at which the two patches are equal:

    L1 raw          the diff text is byte-identical
    L2 edits        same added/removed lines, in the same order and files; ignores diff metadata (index lines, hunk
                    headers, line numbers), context lines, and test and documentation files
    L3 whitespace   L2 with all whitespace and blank lines removed
    L4 comments     L3 with # comments removed and quote style unified
    L5 tokens       L4 with line breaks removed: one token stream per file and side (added / removed)

Levels L2-L5 also require every edit to sit in the same place: each block of changed lines is placed by its nearest
unchanged neighbour line before and after it (compared as text at the same level; line numbers are not used, because
some gold patches were made against a slightly different version of the file). The same lines added elsewhere are a
different change (e.g. another statement order); such pairs are reported as "same edits, other places". Pairs equal at
no level get similarity scores. Nothing is applied or run; only the patch text is used.
ami-agent's patches are the normalized ones evaluated on our server.

    python main_experiment/task_agent_sampling/3_patches/analyse_patches.py      # from the repository root

Needs part 2 (2_agents/tables/tasks_agents.csv), pandas, matplotlib. Writes tables/ and figures/ next to this file.
"""
import difflib
import json
import re
import sys
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "swe-patch-evaluator"))
sys.path.insert(0, str(HERE.parent / "1_tasks"))
from analyse_tasks import file_kind  # noqa: E402
from swe_patch_evaluator.normalize import normalize, split_files  # noqa: E402

PREP = ROOT / "main_experiment/data_preparation"
TASKS = HERE.parent / "2_agents/tables/tasks_agents.csv"
TABLES, FIGURES = HERE / "tables", HERE / "figures"
LEVELS = ["L1 raw", "L2 edits", "L3 whitespace", "L4 comments", "L5 tokens"]
PAIRS = [("gold", "mini"), ("gold", "ami"), ("mini", "ami")]
CATS = ["both pass", "mini only", "ami only", "both fail"]
PAIR_COLORS = {"gold × mini": "#805ad5", "gold × ami": "#d69e2e", "mini × ami": "#2b6cb0"}
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@")
TOKEN = re.compile(r"\w+|[^\w\s]")


def strip_comment(line: str) -> str:
    """Remove a # comment that is not inside a string literal."""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == "\\":
                continue
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#":
            return line[:i]
    return line


def edits(patch: str) -> dict:
    """Code files of a patch -> ordered changed lines [(sign, text)], the edits as (old line, sign, text) and the
    base-file lines the patch shows (context and removed lines)."""
    out = {"files": {}, "items": {}, "doc_or_test_files": []}
    for _, path, diff in split_files(patch or ""):
        if file_kind(path) in ("doc", "test"):
            out["doc_or_test_files"].append(path)
            continue
        changed, items = [], []
        for line in diff.splitlines():
            if HUNK.match(line):
                items.append(("@", ""))
                continue
            if line.startswith(("+++", "---", "diff --git", "index ", "new file", "deleted file", "similarity",
                                "rename ", "old mode", "new mode", "\\")):
                continue
            if line[:1] in "+-":
                changed.append((line[0], line[1:]))
                items.append((line[0], line[1:]))
            else:
                items.append((" ", line[1:]))
        if changed:
            out["files"][path] = changed
            out["items"][path] = items
    return out


def view(e: dict, level: str):
    """The comparable form of a patch at one level."""
    files = e["files"]
    if level == "L2 edits":
        return tuple((p, tuple(files[p])) for p in sorted(files))
    rows = {}
    for p in sorted(files):
        lines = [(s, t) for s, t in files[p]]
        if level in ("L4 comments", "L5 tokens"):
            lines = [(s, strip_comment(t).replace("'", '"')) for s, t in lines]
        lines = [(s, re.sub(r"\s+", "", t)) for s, t in lines]
        lines = [(s, t) for s, t in lines if t]
        if level == "L5 tokens":
            raw = {s: " ".join(t for sign, t in files[p] if sign == s) for s in "+-"}
            rows[p] = tuple((s, tuple(TOKEN.findall(strip_lines(raw[s])))) for s in "+-")
        elif lines:
            rows[p] = tuple(lines)
    return tuple((p, rows[p]) for p in sorted(rows))


def prepare(text: str, level: str) -> str:
    if level in ("L4 comments", "L5 tokens"):
        text = strip_comment(text).replace("'", '"')
    return text if level == "L2 edits" else re.sub(r"\s+", "", text)


def blocks(items: list, level: str) -> list:
    """Blocks of changed lines with their nearest unchanged neighbours: (before, changes, after); None = not shown."""
    seq = [(s, prepare(x, level)) for s, x in items]
    if level != "L2 edits":
        seq = [(s, x) for s, x in seq if s == "@" or x]
    out, i = [], 0
    while i < len(seq):
        if seq[i][0] not in "+-":
            i += 1
            continue
        j = i
        while j < len(seq) and seq[j][0] in "+-":
            j += 1
        before = seq[i - 1][1] if i > 0 and seq[i - 1][0] == " " else None
        after = seq[j][1] if j < len(seq) and seq[j][0] == " " else None
        change = tuple(seq[i:j])
        if level == "L5 tokens":
            change = tuple((s, tuple(TOKEN.findall(" ".join(x for sign, x in change if sign == s)))) for s in "-+")
        out.append((before, change, after))
        i = j
    return out


def same_result(ea: dict, eb: dict, level: str) -> bool:
    """Same changes in the same places: every block has the same neighbours where both patches show them."""
    if set(ea["files"]) != set(eb["files"]):
        return False
    for path in ea["files"]:
        ba, bb = blocks(ea["items"][path], level), blocks(eb["items"][path], level)
        if len(ba) != len(bb):
            return False
        for (b1, c1, a1), (b2, c2, a2) in zip(ba, bb):
            if c1 != c2 or (b1 is not None and b2 is not None and b1 != b2) or \
                    (a1 is not None and a2 is not None and a1 != a2):
                return False
    return True


def strip_lines(text: str) -> str:
    return " ".join(strip_comment(t).replace("'", '"') for t in text.split("\n"))


def similarity(a: dict, b: dict) -> dict:
    la = [f"{p}|{s}{re.sub(chr(92) + 's+', '', t)}" for p in sorted(a["files"]) for s, t in a["files"][p]
          if t.strip()]
    lb = [f"{p}|{s}{re.sub(chr(92) + 's+', '', t)}" for p in sorted(b["files"]) for s, t in b["files"][p]
          if t.strip()]
    sa, sb = set(la), set(lb)
    fa, fb = set(a["files"]), set(b["files"])
    return {
        "line_similarity": round(difflib.SequenceMatcher(None, la, lb, autojunk=False).ratio(), 3) if la or lb else 1.0,
        "line_jaccard": round(len(sa & sb) / len(sa | sb), 3) if sa | sb else 1.0,
        "file_jaccard": round(len(fa & fb) / len(fa | fb), 3) if fa | fb else 1.0,
        "lines_only_in_first": len(sa - sb),
        "lines_only_in_second": len(sb - sa),
    }


def compare(pa: str, pb: str, ea: dict, eb: dict) -> dict:
    level = None
    if pa.strip() and pa.rstrip("\n") == pb.rstrip("\n"):
        level = "L1 raw"
    else:
        for lv in LEVELS[1:]:
            if ea["files"] and view(ea, lv) == view(eb, lv):
                level = lv
                break
    same_positions = level == "L1 raw" or (level is not None and same_result(ea, eb, level))
    if level and not same_positions:
        level = f"same edits, other places ({level})"
    identical = level is not None and not level.startswith("same edits")
    return {"level": level or "not identical", "identical": identical,
            "same_positions": same_positions,
            "doc_or_test_differ": sorted(ea["doc_or_test_files"]) != sorted(eb["doc_or_test_files"]),
            **similarity(ea, eb)}


def groups(row: dict) -> str:
    """Patches equal at any level, as groups, e.g. {gold, ami} {mini}."""
    parent = {a: a for a in ("gold", "mini", "ami")}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    for a, b in PAIRS:
        if row[f"{a}_{b}_identical"]:
            parent[find(b)] = find(a)
    sets = {}
    for a in ("gold", "mini", "ami"):
        sets.setdefault(find(a), []).append(a)
    if len(sets) == 3:
        return "all different"
    return " ".join("{" + ", ".join(s) + "}" for s in sorted(sets.values(), key=lambda s: (-len(s), s)))


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    tasks = pd.read_csv(TASKS)
    ds = {json.loads(l)["instance_id"]: json.loads(l) for l in (ROOT / "dataset/SWE-bench-Live_lite/lite.jsonl").open()}
    mini_p = json.loads((PREP / "before_evaluation/mini-swe-agent_gpt-6.1-sol/preds/preds.json").read_text())
    ami_p = json.loads((PREP / "before_evaluation/ami-agent/preds/preds.json").read_text())
    pairs, rows = [], []
    for _, t in tasks.iterrows():
        tid = t.instance_id
        patches = {"gold": ds[tid]["patch"], "mini": mini_p[tid]["model_patch"] or "",
                   "ami": normalize(ami_p[tid]["model_patch"] or "", True, "overlapping", ds[tid]["test_patch"])[0]}
        e = {k: edits(v) for k, v in patches.items()}
        row = {"instance_id": tid, "repo": t.repo, "category": t.category,
               "gold_lines_changed": t.gold_lines_changed, "mini_resolved": t.mini, "ami_resolved": t.ami,
               "ami_empty": not patches["ami"].strip()}
        for a, b in PAIRS:
            if not patches[a].strip() or not patches[b].strip():
                c = {"level": "empty patch", "identical": False, "same_positions": False, "doc_or_test_differ": False,
                     "line_similarity": 0.0, "line_jaccard": 0.0, "file_jaccard": 0.0,
                     "lines_only_in_first": np.nan, "lines_only_in_second": np.nan}
            else:
                c = compare(patches[a], patches[b], e[a], e[b])
            pairs.append({"instance_id": tid, "repo": t.repo, "category": t.category, "pair": f"{a} × {b}",
                          "first": a, "second": b, **c})
            row[f"{a}_{b}_level"] = c["level"]
            row[f"{a}_{b}_identical"] = c["identical"]
            row[f"{a}_{b}_line_similarity"] = c["line_similarity"]
        row["groups"] = groups(row)
        rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(pairs)


def tables(tasks: pd.DataFrame, pairs: pd.DataFrame) -> None:
    TABLES.mkdir(exist_ok=True)
    tasks.to_csv(TABLES / "tasks_groups.csv", index=False)
    pairs.to_csv(TABLES / "pairs.csv", index=False)
    other = sorted(pairs.level[pairs.level.str.startswith("same edits")].unique())
    order = LEVELS + other + ["not identical", "empty patch"]

    lv = pd.crosstab(pairs.level, pairs.pair).reindex(index=order, columns=list(PAIR_COLORS), fill_value=0)
    lv.loc["identical at any level"] = lv.loc[LEVELS].sum()
    lv.to_csv(TABLES / "T1_levels_by_pair.csv")

    cum = pd.DataFrame({p: [int(pairs[(pairs.pair == p) & pairs.level.isin(LEVELS[:i + 1])].shape[0])
                            for i in range(len(LEVELS))] for p in PAIR_COLORS}, index=[f"≤ {l}" for l in LEVELS])
    cum.to_csv(TABLES / "T2_cumulative_identical.csv")

    ident = pairs[pairs.identical].groupby(["category", "pair"]).size().unstack(fill_value=0) \
        .reindex(index=CATS, columns=list(PAIR_COLORS), fill_value=0)
    n = tasks.category.value_counts().reindex(CATS)
    ident.insert(0, "tasks", n)
    ident.to_csv(TABLES / "T3_identical_by_category.csv")

    g = pd.crosstab(tasks.groups, tasks.category).reindex(columns=CATS, fill_value=0)
    g["all"] = g.sum(axis=1)
    g.sort_values("all", ascending=False).to_csv(TABLES / "T4_groups.csv")

    ne = pairs[~pairs.identical & (pairs.level != "empty patch")]
    bins = [-0.001, 0.25, 0.5, 0.75, 0.9, 1.0]
    labels = ["0–0.25", "0.25–0.5", "0.5–0.75", "0.75–0.9", "0.9–1"]
    sim = pd.crosstab(pd.cut(ne.line_similarity, bins, labels=labels), ne.pair) \
        .reindex(columns=list(PAIR_COLORS), fill_value=0)
    sim.to_csv(TABLES / "T5_similarity_of_non_identical.csv")

    pairs.assign(other_places=pairs.level.str.startswith("same edits")).groupby("pair").agg(
        identical=("identical", "sum"), same_edits_other_places=("other_places", "sum"),
        identical_but_doc_or_test_files_differ=("doc_or_test_differ", lambda s: int((s & pairs.loc[s.index,
                                                                                    "identical"]).sum()))) \
        .reindex(list(PAIR_COLORS)).to_csv(TABLES / "T6_identical_pairs_checks.csv")

    near = pairs[~pairs.identical & (pairs.line_similarity >= 0.9)].sort_values("line_similarity", ascending=False)
    near[["instance_id", "category", "pair", "level", "line_similarity", "lines_only_in_first",
          "lines_only_in_second"]] \
        .to_csv(TABLES / "T7_near_identical.csv", index=False)
    pairs[(pairs.identical & (pairs.level != "L1 raw")) | pairs.level.str.startswith("same edits")][
        ["instance_id", "category", "pair", "level"]] \
        .sort_values(["level", "pair"]).to_csv(TABLES / "T8_identical_after_normalization.csv", index=False)


def figures(tasks: pd.DataFrame, pairs: pd.DataFrame) -> None:
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

    cum = pd.read_csv(TABLES / "T2_cumulative_identical.csv", index_col=0)
    fig, ax = plt.subplots(figsize=(6, 3.2))
    for p, c in PAIR_COLORS.items():
        ax.plot(range(len(LEVELS)), cum[p], "o-", color=c, label=p)
        ax.text(len(LEVELS) - 1 + 0.08, cum[p].iloc[-1], str(cum[p].iloc[-1]), va="center", color=c)
    ax.set_xticks(range(len(LEVELS)), LEVELS)
    ax.set_ylabel("identical pairs (of 274)")
    ax.set_ylim(0, None)
    ax.legend(frameon=False)
    ax.set_title("F1. Identical pairs as more differences are ignored", loc="left")
    fig.savefig(FIGURES / "F1_cumulative_identical.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    t3 = pd.read_csv(TABLES / "T3_identical_by_category.csv", index_col=0)
    share = t3[list(PAIR_COLORS)].div(t3.tasks, axis=0)
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    x = np.arange(len(CATS))
    for i, p in enumerate(PAIR_COLORS):
        bars = ax.bar(x + (i - 1) * 0.26, share[p], 0.26, color=PAIR_COLORS[p], label=p)
        for b, v in zip(bars, t3[p]):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, str(v), ha="center", fontsize=7.5)
    ax.set_xticks(x, [f"{c}\n(n={n})" for c, n in zip(CATS, t3.tasks)])
    ax.set_ylabel("share of tasks with an identical pair")
    ax.set_ylim(0, max(0.6, share.values.max() + 0.08))
    ax.legend(frameon=False)
    ax.set_title("F2. Identical pairs (any level) by outcome category", loc="left")
    fig.savefig(FIGURES / "F2_identical_by_category.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    ne = pairs[~pairs.identical & (pairs.level != "empty patch")]
    fig, ax = plt.subplots(figsize=(6, 3.2))
    bins = np.linspace(0, 1, 21)
    for p, c in PAIR_COLORS.items():
        ax.hist(ne.loc[ne.pair == p, "line_similarity"], bins=bins, histtype="step", lw=1.6, color=c,
                label=f"{p} (n={int((ne.pair == p).sum())})")
    ax.set_xlabel("line similarity (0 = nothing in common, 1 = same changed lines)")
    ax.set_ylabel("pairs")
    ax.legend(frameon=False)
    ax.set_title("F3. How similar the non-identical pairs are", loc="left")
    fig.savefig(FIGURES / "F3_similarity_non_identical.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    g = pd.read_csv(TABLES / "T4_groups.csv", index_col=0)
    g = g[CATS]
    fig, ax = plt.subplots(figsize=(6.5, 0.45 * len(g) + 1.2))
    left = np.zeros(len(g))
    colors = {"both pass": "#2f855a", "mini only": "#805ad5", "ami only": "#d69e2e", "both fail": "#c53030"}
    for c in CATS:
        ax.barh(g.index, g[c], left=left, color=colors[c], label=c)
        left += g[c].values
    for y, v in enumerate(left):
        ax.text(v + 1, y, str(int(v)), va="center")
    ax.invert_yaxis()
    ax.set_xlabel("tasks")
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.4, -0.12 - 0.6 / len(g)))
    ax.set_title("F4. Which patches are identical in each task (groups of equal patches)", loc="left")
    fig.savefig(FIGURES / "F4_groups.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    tasks, pairs = build()
    tables(tasks, pairs)
    figures(tasks, pairs)
    print(pd.read_csv(TABLES / "T1_levels_by_pair.csv", index_col=0).to_string())
    print(f"tables: {TABLES}\nfigures: {FIGURES}")


if __name__ == "__main__":
    main()
