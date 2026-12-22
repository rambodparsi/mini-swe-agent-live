"""Part 3 of task_agent_sampling: which patches are identical, by static comparison of the patch text.

For each of the 274 gold-passing tasks, the pairs gold x mini, gold x ami and mini x ami are put into one class:

    exact                     the diff text is byte-identical
    Type-1                    the same change in the same place, ignoring whitespace, layout and comments
    same change, other place  the same Type-1 change, made next to other lines of the file
    Type-2                    the same place; the changes differ only in identifiers and literals
    different                 none of these; a token similarity score (difflib.SequenceMatcher) says how close
    empty patch               one of the two patches is empty
    no code change            neither patch changes a code file (only tests or documentation)

Only exact and Type-1 count as identical. Type-1 and Type-2 follow the clone types of Roy, Cordy & Koschke (2009); the
"same place" condition follows the change clones of Madeiral & Durieux (2021); see README.md.

What is compared: the changed lines of code files (test and documentation files are listed separately), grouped into
blocks of consecutive changed lines. A block's place is its nearest unchanged neighbour line before and after it, as
text; line numbers are not used, because diff tools place changes differently (Nugroho et al. 2020) and some gold
patches were made against a slightly different version of the file. Nothing is applied or run.
ami-agent's patches are the normalized ones evaluated on our server.

    python main_experiment/task_agent_sampling/3_patches/analyse_patches.py      # from the repository root

Needs part 2 (2_agents/tables/tasks_agents.csv), pandas and matplotlib. Writes tables/, figures/ and examples.md.
"""
import difflib
import io
import json
import keyword
import re
import sys
import tokenize
from pathlib import Path, PurePosixPath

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
PAIRS = [("gold", "mini"), ("gold", "ami"), ("mini", "ami")]
PAIR_NAMES = [f"{a} × {b}" for a, b in PAIRS]
CATS = ["both pass", "mini only", "ami only", "both fail"]
CLASSES = ["exact", "Type-1", "same change, other place", "Type-2", "different", "empty patch", "no code change"]
IDENTICAL = {"exact", "Type-1"}
CLASS_COLORS = {"exact": "#1a365d", "Type-1": "#3182ce", "same change, other place": "#90cdf4",
                "Type-2": "#ed8936", "different": "#cbd5e0", "empty patch": "#fc8181", "no code change": "#f6e05e"}
HASH_COMMENTS = {".py", ".pyi", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".txt", ".pyx"}
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@")
META = ("+++", "---", "diff --git", "index ", "new file", "deleted file", "similarity", "rename ", "old mode",
        "new mode", "\\")
STRING = re.compile(r"[rRbBuUfF]{0,2}(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')")
NUMBER = re.compile(r"\b\d[\w.]*")
NAME = re.compile(r"\b[A-Za-z_]\w*\b")
TOKEN = re.compile(r"\w+|[^\w\s]")
KEEP = set(keyword.kwlist) | set(getattr(keyword, "softkwlist", []))


def scan_comment(line: str) -> str:
    """Cut a # comment outside string literals (for text that the tokenizer cannot read)."""
    quote, i = None, 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#":
            return line[:i]
        i += 1
    return line


def strip_comments(lines: list[str], path: str) -> list[str]:
    """Remove # comments from a run of lines: Python's tokenizer where it can read them, else a simple scanner."""
    suffix = PurePosixPath(path).suffix.lower()
    if suffix not in HASH_COMMENTS:
        return lines
    out = list(lines)
    if suffix in (".py", ".pyi", ".pyx"):
        done = set()
        try:
            for tok in tokenize.generate_tokens(io.StringIO("\n".join(lines) + "\n").readline):
                row = tok.start[0] - 1
                if tok.type == tokenize.COMMENT and row < len(out):
                    out[row] = out[row][:tok.start[1]]
                done.add(row)
        except (tokenize.TokenError, IndentationError, SyntaxError):
            pass
        return [x if i in done else scan_comment(x) for i, x in enumerate(out)]
    return [scan_comment(x) for x in out]


def squeeze(text: str) -> str:
    """Remove whitespace outside string literals (inside a string it is data, not layout)."""
    out, i = [], 0
    for m in STRING.finditer(text):
        out += [re.sub(r"\s+", "", text[i:m.start()]), m.group(0)]
        i = m.end()
    return "".join(out + [re.sub(r"\s+", "", text[i:])])


def type2(text: str) -> str:
    """Replace literals and identifiers (keeping Python keywords) by placeholders."""
    text = STRING.sub("LIT", text)
    text = NUMBER.sub("LIT", text)
    return NAME.sub(lambda m: m.group(0) if m.group(0) in KEEP | {"LIT"} else "ID", text)


def parse(patch: str) -> dict:
    """Code files of a patch -> hunks as lists of (sign, text); sign ' ' context, '-' removed, '+' added."""
    out = {"files": {}, "doc_or_test_files": []}
    for _, path, diff in split_files(patch or ""):
        if file_kind(path) in ("doc", "test"):
            out["doc_or_test_files"].append(path)
            continue
        hunks, current = [], None
        for line in diff.splitlines():
            if HUNK.match(line):
                current = []
                hunks.append(current)
            elif current is not None and not line.startswith(META):
                current.append((line[:1] if line[:1] in "+-" else " ", line[1:]))
        if any(s in "+-" for h in hunks for s, _ in h):
            out["files"][path] = hunks
    return out


def blocks(parsed: dict, mode: str) -> dict:
    """Per file: blocks (before, removed, added, after) after normalization.

    mode "type1": comments, whitespace (outside string literals) and line breaks removed; lines that become empty are dropped, so changes and
    neighbours that are only blank lines or comments vanish. In Python the indentation of a line is kept (it is
    syntax), except for continuation lines (inside open brackets or after a backslash), whose indentation is free.
    A block whose removed and added code are the same after this (e.g. only a comment changed) is no change. mode "type2": as type1, then identifiers and literals
    replaced by placeholders. Removed and added lines of a block are each joined into one string, so a statement
    wrapped over several lines equals the same statement on one line.
    """
    out = {}
    for path, hunks in parsed["files"].items():
        file_blocks = []
        for hunk in hunks:
            texts = strip_comments([t for _, t in hunk], path)
            python = PurePosixPath(path).suffix.lower() in (".py", ".pyi", ".pyx")
            depth, joined = {"-": 0, "+": 0}, {"-": False, "+": False}
            seq = []
            for (sign, _), text in zip(hunk, texts):
                sides = "-+" if sign == " " else sign
                indent = len(text) - len(text.lstrip())
                opened = python and (depth[sides[0]] > 0 or joined[sides[0]])
                backslash = text.rstrip().endswith("\\")
                text = text.rstrip().removesuffix("\\")
                for side in sides:
                    code = STRING.sub("", text)
                    depth[side] = max(0, depth[side] + sum(map(code.count, "([{")) - sum(map(code.count, ")]}")))
                    joined[side] = backslash
                text = type2(text) if mode == "type2" else text
                text = squeeze(text)
                if text:
                    seq.append((sign, text if not python or opened else f"{indent}>{text}"))
            i = 0
            while i < len(seq):
                if seq[i][0] == " ":
                    i += 1
                    continue
                j = i
                while j < len(seq) and seq[j][0] != " ":
                    j += 1
                before = seq[i - 1][1] if i > 0 else None
                after = seq[j][1] if j < len(seq) else None
                removed = "".join(t for s, t in seq[i:j] if s == "-")
                added = "".join(t for s, t in seq[i:j] if s == "+")
                if removed != added:
                    file_blocks.append((before, removed, added, after))
                i = j
        if file_blocks:
            out[path] = file_blocks
    return out


def same_place(a: dict, b: dict) -> bool:
    """Same blocks with the same content and compatible neighbours (a neighbour a patch does not show is no conflict)."""
    if set(a) != set(b):
        return False
    for path in a:
        if len(a[path]) != len(b[path]):
            return False
        for (b1, r1, d1, a1), (b2, r2, d2, a2) in zip(a[path], b[path]):
            if (r1, d1) != (r2, d2):
                return False
            if (b1 is not None and b2 is not None and b1 != b2) or (a1 is not None and a2 is not None and a1 != a2):
                return False
    return True


def same_change(a: dict, b: dict) -> bool:
    """Same removed and added code per file, wherever it is made."""
    flat = lambda x: {p: ("".join(r for _, r, _, _ in bl), "".join(d for _, _, d, _ in bl)) for p, bl in x.items()}
    return bool(a) and flat(a) == flat(b)


def similarity(a: dict, b: dict) -> float:
    """difflib.SequenceMatcher ratio of the changed code as tokens (Type-1 normalized), with file and +/- markers.

    Tokens, not whole lines, so that two lines that differ in one name or literal still count as mostly alike.
    """
    def tokens(x):
        out = []
        for p in sorted(x):
            out.append(f"FILE:{p}")
            for _, r, d, _ in x[p]:
                out += ["-"] + TOKEN.findall(r) + ["+"] + TOKEN.findall(d)
        return out
    return round(difflib.SequenceMatcher(None, tokens(a), tokens(b), autojunk=False).ratio(), 3)


def classify(pa: str, pb: str, ea: dict, eb: dict) -> dict:
    base = {"doc_or_test_files_differ": sorted(ea["doc_or_test_files"]) != sorted(eb["doc_or_test_files"])}
    if not pa.strip() or not pb.strip():
        return base | {"class": "empty patch", "similarity": np.nan}
    t1a, t1b = blocks(ea, "type1"), blocks(eb, "type1")
    if not t1a and not t1b:
        return base | {"class": "exact" if pa.rstrip("\n") == pb.rstrip("\n") else "no code change",
                       "similarity": np.nan}
    if pa.rstrip("\n") == pb.rstrip("\n"):
        cls = "exact"
    elif same_place(t1a, t1b):
        cls = "Type-1"
    elif same_change(t1a, t1b):
        cls = "same change, other place"
    elif same_place(blocks(ea, "type2"), blocks(eb, "type2")):
        cls = "Type-2"
    else:
        cls = "different"
    return base | {"class": cls, "similarity": similarity(t1a, t1b)}


def groups(row: dict) -> str:
    """Patches that are identical (exact or Type-1), as groups, e.g. {gold, ami} {mini}."""
    parent = {a: a for a in ("gold", "mini", "ami")}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    for a, b in PAIRS:
        if row[f"{a} × {b}"] in IDENTICAL:
            parent[find(b)] = find(a)
    sets = {}
    for a in ("gold", "mini", "ami"):
        sets.setdefault(find(a), []).append(a)
    if len(sets) == 3:
        return "all different"
    return " ".join("{" + ", ".join(s) + "}" for s in sorted(sets.values(), key=lambda s: (-len(s), s)))


def load_patches(tasks: pd.DataFrame) -> dict:
    ds = {json.loads(l)["instance_id"]: json.loads(l) for l in (ROOT / "dataset/SWE-bench-Live_lite/lite.jsonl").open()}
    mini_p = json.loads((PREP / "before_evaluation/mini-swe-agent_gpt-6.1-sol/preds/preds.json").read_text())
    ami_p = json.loads((PREP / "before_evaluation/ami-agent/preds/preds.json").read_text())
    return {t: {"gold": ds[t]["patch"], "mini": mini_p[t]["model_patch"] or "",
                "ami": normalize(ami_p[t]["model_patch"] or "", True, "overlapping", ds[t]["test_patch"])[0]}
            for t in tasks.instance_id}


def build() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    tasks = pd.read_csv(TASKS)
    patches = load_patches(tasks)
    pairs, rows = [], []
    for _, t in tasks.iterrows():
        p = patches[t.instance_id]
        parsed = {k: parse(v) for k, v in p.items()}
        row = {"instance_id": t.instance_id, "repo": t.repo, "category": t.category,
               "gold_lines_changed": t.gold_lines_changed}
        for a, b in PAIRS:
            c = classify(p[a], p[b], parsed[a], parsed[b])
            pairs.append({"instance_id": t.instance_id, "repo": t.repo, "category": t.category,
                          "pair": f"{a} × {b}", **c})
            row[f"{a} × {b}"] = c["class"]
        row["groups"] = groups(row)
        rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(pairs), patches


def tables(tasks: pd.DataFrame, pairs: pd.DataFrame) -> None:
    TABLES.mkdir(exist_ok=True)
    tasks.to_csv(TABLES / "tasks_groups.csv", index=False)
    pairs.to_csv(TABLES / "pairs.csv", index=False)

    t1 = pd.crosstab(pairs["class"], pairs.pair).reindex(index=CLASSES, columns=PAIR_NAMES, fill_value=0)
    t1.loc["identical (exact + Type-1)"] = t1.loc[list(IDENTICAL)].sum()
    t1.loc["identical, but test or doc files differ"] = [
        int(((pairs.pair == p) & pairs["class"].isin(IDENTICAL) & pairs.doc_or_test_files_differ).sum())
        for p in PAIR_NAMES]
    t1.to_csv(TABLES / "T1_classes_by_pair.csv")

    t2 = pd.crosstab([pairs.category, pairs.pair], pairs["class"]).reindex(
        index=pd.MultiIndex.from_product([CATS, PAIR_NAMES]), columns=CLASSES, fill_value=0)
    t2.insert(0, "tasks", t2.sum(axis=1))
    t2.index.names = ["category", "pair"]
    t2.to_csv(TABLES / "T2_classes_by_category.csv")

    g = pd.crosstab(tasks.groups, tasks.category).reindex(columns=CATS, fill_value=0)
    g["all"] = g.sum(axis=1)
    g.sort_values("all", ascending=False).to_csv(TABLES / "T3_groups.csv")

    diff = pairs[pairs["class"] == "different"]
    bands = pd.cut(diff.similarity, [-0.001, 0.25, 0.5, 0.75, 0.9, 1.0],
                   labels=["0–0.25", "0.25–0.5", "0.5–0.75", "0.75–0.9", "0.9–1"])
    t4 = pd.crosstab(bands, diff.pair).reindex(columns=PAIR_NAMES, fill_value=0)
    t4.loc["median"] = [diff.loc[diff.pair == p, "similarity"].median() for p in PAIR_NAMES]
    t4.to_csv(TABLES / "T4_similarity_of_different_pairs.csv")

    pairs[~pairs["class"].isin(["exact", "different"])].sort_values(["class", "pair", "instance_id"])[
        ["instance_id", "category", "pair", "class", "similarity", "doc_or_test_files_differ"]] \
        .to_csv(TABLES / "T5_non_exact_identity_cases.csv", index=False)


def figures(pairs: pd.DataFrame) -> None:
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    shown = [c for c in CLASSES if (pairs["class"] == c).any()]

    def stacked(ax, counts: pd.DataFrame, labels: list[str]):
        left = np.zeros(len(counts))
        for c in shown:
            v = counts[c].values
            ax.barh(labels, v, left=left, color=CLASS_COLORS[c], label=c, edgecolor="white", linewidth=0.5)
            for y, (x0, w) in enumerate(zip(left, v)):
                if w >= 4:
                    ax.text(x0 + w / 2, y, str(int(w)), ha="center", va="center", fontsize=7.5,
                            color="white" if c in ("exact", "Type-1") else "black")
            left += v
        ax.invert_yaxis()

    t1 = pd.crosstab(pairs.pair, pairs["class"]).reindex(index=PAIR_NAMES, columns=shown, fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 2.4))
    stacked(ax, t1, PAIR_NAMES)
    ax.set_xlabel("tasks (274 per pair)")
    ax.legend(frameon=False, ncol=4, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.45, -0.3))
    ax.set_title("F1. How each pair of patches compares (one class per task)", loc="left")
    fig.savefig(FIGURES / "F1_classes_by_pair.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(10, 2.8), sharey=True)
    for ax, p in zip(axes, PAIR_NAMES):
        sub = pairs[pairs.pair == p]
        counts = pd.crosstab(sub.category, sub["class"]).reindex(index=CATS, columns=shown, fill_value=0)
        stacked(ax, counts, [f"{c} ({n})" for c, n in zip(CATS, counts.sum(axis=1))])
        ax.set_title(p, loc="left")
        ax.set_xlabel("tasks")
    fig.suptitle("F2. The same classes by outcome category", x=0.02, ha="left")
    fig.tight_layout()
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, ncol=len(shown), fontsize=7.5, loc="upper center",
               bbox_to_anchor=(0.5, 0.0))
    fig.savefig(FIGURES / "F2_classes_by_category.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


ROY = "[Roy et al. 2009](https://doi.org/10.1016/j.scico.2009.02.007)"
CLASS_NOTES = {
    "exact": (
        "The two diff files are the same text, character for character. This is the strictest notion of identity; "
        "SWE-RL uses exact match with the oracle patch as a discrete reward in an ablation of its similarity reward "
        "([Wei et al. 2025](https://arxiv.org/abs/2502.18449)). No agent patch is exact with gold, because the diff text "
        "also holds hunk headers and context lines, which depend on the tool that made the diff (see Type-1)."),
    "Type-1": (
        f"A Type-1 clone is code that is identical except for whitespace, layout and comments ({ROY}). Program repair "
        "studies use the same rule to call a generated patch correct without running it: identical to the developer "
        "patch after excluding whitespace, layout and comments "
        "([Liu et al. 2020](https://doi.org/10.1145/3377811.3380338)); PatchDiff skips pairs that are syntactically "
        "identical without comments before differential test generation "
        "([Wang et al. 2026](https://doi.org/10.1145/3744916.3764576)). Here the change must "
        "also be made in the same place, judged by its neighbour lines. In Python, indentation is syntax and is kept."),
    "same change, other place": (
        "The same Type-1 change, but next to other lines of the file. Madeiral & Durieux call identical changes made "
        "in contexts that are not similar \"Type E\" change clones "
        "([Madeiral & Durieux 2021](https://doi.org/10.1109/msr52588.2021.00064)). The place is judged by neighbour "
        "lines, not line numbers, because diff tools place the same change differently "
        "([Nugroho et al. 2020](https://doi.org/10.1007/s10664-019-09772-z)). The place can matter (an assignment "
        "before or after the line that uses it), so this class does not count as identical."),
    "Type-2": (
        f"A Type-2 clone is structurally identical code that differs in identifiers, literals or types, besides "
        f"whitespace, layout and comments ({ROY}; [Bellon et al. 2007](https://doi.org/10.1109/tse.2007.70725) (not "
        "read in full)). Here string and number literals and names are replaced by placeholders; Python keywords stay. "
        "One changed name or string can change what the code does, so this class is a near miss, not identical."),
    "different": (
        f"None of the above. This covers Type-3 clones (statements added, changed or removed) and Type-4 clones, code "
        f"that does the same thing with a different text ({ROY}). Whether two different patches behave the same cannot "
        "be decided from the text; that is what differential test generation is for "
        "([Wang et al. 2026](https://doi.org/10.1145/3744916.3764576)). The similarity score is the "
        "difflib.SequenceMatcher ratio that SWE-RL uses as its reward "
        "([Wei et al. 2025](https://arxiv.org/abs/2502.18449)), here on the tokens of the changed code."),
    "empty patch": (
        "One of the two patches changes nothing. All empty patches are ami-agent's, after the normalization in "
        "data_preparation; as in part 2, an empty patch counts as a failure."),
    "no code change": (
        "Neither patch changes a code file, only tests or documentation. No pair in this data falls here."),
}
HEADERS = (" The text after `@@` in a hunk header is only a label added by the diff tool: gold's diffs label a hunk "
           "with the nearest `def` or `class` line above it at any indentation, the agents' `git diff` with the "
           "nearest line at column 0. The label is ignored.")
EXAMPLES = {
    "exact": [("keras-team__keras-20389", "mini × ami",
               "Both agents change `ValueError` to `IndexError` with the same one-line edit, and their diffs agree to "
               "the last character, hunk header included.")],
    "Type-1": [("keras-team__keras-20389", "gold × ami",
                "The same edit at the same line (699) of the same file. Only the hunk header differs: gold's names "
                "`convert_revived_tensor`, a function nested inside `deserialize_node` and defined above the change, "
                "while ami's `git diff` names the enclosing top-level function `deserialize_node`. The code change is "
                "identical, the diff text is not." + HEADERS),
               ("matplotlib__matplotlib-29486", "gold × mini",
                "The same assignment. Gold wraps it over two lines with a backslash; mini writes it on one line and "
                "adds a comment. Without comments and layout it is the same statement. The hunk headers differ "
                "(`def stem` vs `class Axes`) for the reason given above. Both patches pass.")],
    "same change, other place": [
        ("matplotlib__matplotlib-29285", "gold × mini",
         "Both add `ps = np.asarray(ps)`. Gold adds it after `n = len(ps)`, mini before it. The order does not change "
         "what the function does (`len` gives the same result for the list and the array), and both pass."),
        ("reflex-dev__reflex-4266", "gold × mini",
         "Both add the same config field and the same Next.js setting, but in other places: the field after "
         "`bun_path` (gold) or after `timeout` (mini), and the setting after (gold) or before (mini) "
         "`trailingSlash`. The tests compare the generated config string, `{... trailingSlash: true, "
         "staticPageGenerationTimeout: 60}`, with the keys in this order, so the place decides the outcome: gold "
         "passes and mini fails.")],
    "Type-2": [
        ("conan-io__conan-17366", "gold × ami",
         "The same warning in the same place; only the value of `warn_tag` differs (`\"risk\"` vs "
         "`\"options_conflict\"`). The test looks for `WARN: risk: There are options conflicts ...` in the output, so "
         "this one literal decides the outcome: gold passes and ami fails. The hunk headers differ for the reason "
         "given under Type-1."),
        ("privacyidea__privacyidea-4233", "gold × ami",
         "The same two lines with another dictionary key: gold writes `\"link\"`, ami `\"otpauth\"`. The tests check "
         "`detail.get(\"link\")`, so gold passes and ami fails.")],
    "different": [
        ("reata__sqllineage-694", "mini × ami",
         "Both add `\"INSERT\"` to the keyword list of the sqlfluff parser (`extractors/create_insert.py`); only ami "
         "also adds it to `TARGET_TABLE_TOKENS` of the sqlparse parser (`handlers/target.py`), as gold does. With one edit missing, the pair is different "
         "(similarity 0.67): ami passes and mini fails. Gold × ami is Type-1: gold's extras are only comments, one of them on the "
         "unchanged `\"OVERWRITE\",` line, which is no code change."),
        ("sympy__sympy-27462", "gold × mini",
         "Both fix the missing space after `not` in printed Python code: gold adds `' '` where `not` is printed, mini "
         "puts the space into the operator table. Gold also adds a contributor to `.mailmap`, which our file rule "
         "counts as a code file. No changed token is shared (similarity 0.0), yet both pass: a possible Type-4 pair, "
         "which only tests can confirm (mini's change would also affect any other use of the `not` entry).")],
    "empty patch": [("shapely__shapely-2255", "gold × ami",
                     "Gold adds the same two-line guard to `_multipoint_from_flatcoords` and "
                     "`_linestring_from_flatcoords` (each hunk header names the function above the hunk); ami-agent's "
                     "patch is empty. Gold passes and ami fails.")],
}
OUTCOMES = {"both pass": ("passes", "passes"), "mini only": ("passes", "fails"), "ami only": ("fails", "passes"),
            "both fail": ("fails", "fails")}


def outcome(category: str, agent: str) -> str:
    return "passes" if agent == "gold" else OUTCOMES[category][agent == "ami"]


EXTRA = {("reata__sqllineage-694", "mini × ami"): ["gold"]}


def show(patch: str, limit: int = 40) -> str:
    """The hunks of a patch with their context lines; `# path` before each file."""
    lines = [f"# {l.split(' b/', 1)[-1]}" if l.startswith("diff --git") else l for l in patch.splitlines()
             if not l.startswith(("index ", "+++", "---", "new file", "deleted file", "\\"))]
    return "\n".join(lines[:limit] + ([f"... ({len(lines) - limit} more lines)"] if len(lines) > limit else []))


def seen(patch: str, mode: str, width: int = 90) -> str:
    """What the comparison sees: per block, the neighbour lines and the removed and added code after normalization."""
    cut = lambda x: x if len(x) <= width else x[:width - 3] + "..."
    out = []
    for path, file_blocks in blocks(parse(patch), mode).items():
        for before, removed, added, after in file_blocks:
            out += [f"{path}", f"  above:   {cut(before or '(not shown)')}", f"  removed: {cut(removed or '(nothing)')}",
                    f"  added:   {cut(added or '(nothing)')}", f"  below:   {cut(after or '(not shown)')}"]
    return "\n".join(out) or "(no code change)"


def examples(pairs: pd.DataFrame, patches: dict) -> None:
    out = ["# Examples of each class", "",
           "Each class with its meaning in the literature and real pairs from our data. Headings give each patch's "
           "test outcome. Each patch is shown as its diff (file name as `# path`, hunk header, context lines, `-` "
           "removed and `+` added lines). Below the patches, **what the comparison sees** shows each change block "
           "after normalization: comments, whitespace and line breaks removed, and for Type-2 names (`ID`) and literals "
           "(`LIT`) replaced; a number before `>` is the indentation of a Python line. Two patches are Type-1 when "
           "these blocks are equal, including the lines above and below. All pairs of a class are listed in "
           "[tables/T5_non_exact_identity_cases.csv](tables/T5_non_exact_identity_cases.csv) and "
           "[tables/pairs.csv](tables/pairs.csv). Generated by `analyse_patches.py`.", ""]
    index = pairs.set_index(["instance_id", "pair"])
    for c in CLASSES:
        out += [f"## {c} ({int((pairs['class'] == c).sum())} pairs)", "", CLASS_NOTES[c], ""]
        for task, pair, note in EXAMPLES.get(c, []):
            r = index.loc[(task, pair)]
            if r["class"] != c:
                print(f"warning: {task} {pair} is now {r['class']}, not {c}")
            a, b = pair.split(" × ")
            sim = "" if pd.isna(r.similarity) else f"; similarity {r.similarity}"
            shown = [a, b] + EXTRA.get((task, pair), [])
            out += [f"### {task}: {pair} ({a} {outcome(r.category, a)}, {b} {outcome(r.category, b)}{sim})", "",
                    note, ""]
            for k in shown:
                label = f"**{k}** ({outcome(r.category, k)})" + (", shown for comparison" if k not in (a, b) else "")
                out += [label, "", "```diff", show(patches[task][k]) or "(empty)", "```", ""]
            if c != "empty patch":
                for mode in ["type1", "type2"] if c == "Type-2" else ["type1"]:
                    title = "with names and literals replaced (Type-2 view)" if mode == "type2" else \
                        "without comments and whitespace (Type-1 view)"
                    out += [f"*What the comparison sees, {title}:*", ""]
                    for k in (a, b):
                        out += [f"{k}:", "", "```text", seen(patches[task][k], mode), "```", ""]
    (HERE / "examples.md").write_text("\n".join(out))


def main():
    tasks, pairs, patches = build()
    tables(tasks, pairs)
    figures(pairs)
    examples(pairs, patches)
    print(pd.read_csv(TABLES / "T1_classes_by_pair.csv", index_col=0).to_string())
    print(f"tables: {TABLES}\nfigures: {FIGURES}\nexamples: {HERE / 'examples.md'}")


if __name__ == "__main__":
    main()
