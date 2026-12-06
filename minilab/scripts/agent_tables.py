"""Per-task tables for one agent against others, with the gold patch as a reference column.

python -m minilab.scripts.agent_tables agent_runs
# reads <folder>/<agent>/{preds/preds.json, results/results.json} and <folder>/gold_patch/...; writes <folder>/TABLES.md

Sections: every task; resolved by all agents; by none; the focus agent against the other agents together; and one pair
of other agents against each other. The gold patch is never counted as an agent.
"""

from pathlib import Path

import typer

from minilab.scripts.leaderboard_tables import SYMBOL, anchor, markdown, statuses

app = typer.Typer(add_completion=False)
GOLD = {"resolved": "✅", "failed": "❌", "empty": "⬜", "error": "⚠️", "incomplete": "…", "missing": " "}


@app.command()
def main(
    folder: Path = typer.Argument(..., help="Folder with one subfolder per agent and a gold_patch subfolder"),
    focus: str = typer.Option(
        "mini-swe-agent_gpt-6.1-sol", "--focus", help="The agent the other agents are compared with"
    ),
    gold: str = typer.Option("gold_patch", "--gold", help="Subfolder with the gold patches"),
    pair: str = typer.Option(
        "tianxicode_deepseek-flash:ami-agent", "--pair", help="A:B, two other agents compared in section 5"
    ),
) -> None:
    agents = sorted(d.name for d in folder.iterdir() if (d / "results" / "results.json").exists() and d.name != gold)
    a, b = pair.split(":")
    if focus not in agents or not {a, b} <= set(agents):
        raise SystemExit(f"--focus and --pair must name agents in {folder}: {', '.join(agents)}")
    status = {n: statuses(folder / n) for n in [*agents, gold]}
    others = sorted((n for n in agents if n != focus), key=lambda n: -sum(v == "resolved" for v in status[n].values()))
    cols = [focus, *others]
    tasks = sorted(set().union(*(status[n] for n in agents)))
    solved = {t: [n for n in cols if status[n].get(t) == "resolved"] for t in tasks}
    gold_pass = {t for t in tasks if status[gold].get(t) == "resolved"}
    total = len(tasks)

    def table(chosen: list[str], number: bool = True) -> str:
        header = ["#"] * number + ["instance_id", *cols, "solved by", "gold"]
        rows = [
            [str(i)] * number
            + [
                t,
                *(SYMBOL[status[n].get(t, "missing")] for n in cols),
                str(len(solved[t])),
                GOLD[status[gold].get(t, "missing")],
            ]
            for i, t in enumerate(chosen, 1)
        ]
        return markdown(header, rows)

    def counts(chosen: list[str]) -> str:
        return f"{len(chosen)} tasks; the gold patch passes for {len(gold_pass & set(chosen))} of them."

    doc, contents = [], []

    def section(level: int, heading: str, about: str, *lines: str) -> None:
        contents.append(f"{'  ' * (level - 2)}- [{heading}](#{anchor(heading)}): {about}")
        doc.extend([f"{'#' * level} {heading}", "", *lines, ""])

    resolved_row = [
        "**resolved**", *(f"**{sum(v == 'resolved' for v in status[n].values())}/{total}**" for n in cols), "", f"**{len(gold_pass)}/{total}**"
    ]  # fmt: skip
    section(
        2,
        "1. Every task",
        "each agent's outcome, how many agents solved it, and the gold patch",
        "`solved by` counts agents only (0–" + str(len(cols)) + "); `gold` is the reference patch on our server.",
        "",
        markdown(["instance_id", *cols, "solved by", "gold"], [resolved_row])
        + "\n"
        + table(tasks, number=False).split("\n", 2)[2],
    )
    by_all = [t for t in tasks if len(solved[t]) == len(cols)]
    by_none = [t for t in tasks if not solved[t]]
    section(
        2,
        f"2. Resolved by all agents ({len(by_all)} tasks)",
        "tasks every agent solved",
        counts(by_all),
        "",
        table(by_all),
    )
    section(
        2,
        f"3. Resolved by none of the agents ({len(by_none)} tasks)",
        "tasks no agent solved; gold shows which can be solved here",
        counts(by_none),
        "",
        table(by_none),
    )
    not_focus = [t for t in tasks if set(others) <= set(solved[t]) and focus not in solved[t]]
    only_focus = [t for t in tasks if solved[t] == [focus]]
    section(2, f"4. {focus} vs the other agents", f"tasks all other agents solved but {focus} did not, and the reverse")
    section(
        3,
        f"4a. Resolved by {' and '.join(others)}, not by {focus} ({len(not_focus)} tasks)",
        f"{focus} ❌, all others ✅",
        counts(not_focus),
        "",
        table(not_focus),
    )
    section(
        3,
        f"4b. Resolved by {focus}, by none of the others ({len(only_focus)} tasks)",
        f"only {focus} ✅",
        counts(only_focus),
        "",
        table(only_focus),
    )
    section(
        2, f"5. {a} vs {b}", "tasks one of the two solved and the other did not, with the other columns for reference"
    )
    for part, (x, y) in zip("ab", [(a, b), (b, a)]):
        chosen = [t for t in tasks if x in solved[t] and y not in solved[t]]
        section(
            3,
            f"5{part}. Resolved by {x}, not by {y} ({len(chosen)} tasks)",
            f"{x} ✅, {y} not",
            counts(chosen),
            "",
            table(chosen),
        )

    overview = markdown(
        ["agent", "resolved", "resolved among the tasks whose gold patch passes here"],
        [
            [n, f"**{sum(v == 'resolved' for v in status[n].values())}/{total}**",
             f"{len(gold_pass & {t for t in tasks if status[n].get(t) == 'resolved'})}/{len(gold_pass)}"]
            for n in cols
        ] + [[f"{gold} (reference, not an agent)", f"**{len(gold_pass)}/{total}**", "–"]],
    )  # fmt: skip
    header = [
        f"# {focus} vs other agents, per task",
        "",
        f"{len(cols)} agents and the gold patch on the {total} tasks of SWE-bench-Live lite, from each folder's "
        "`results/results.json` (see [`README.md`](README.md) for where each run comes from and where it was evaluated). "
        f"Rebuild with `python -m minilab.scripts.agent_tables {folder}`.",
        "",
        "## Summary",
        "",
        overview,
        "",
        "- Tasks by number of agents that solved them: "
        + ", ".join(
            f"{k} of {len(cols)}: {sum(len(v) == k for v in solved.values())}" for k in range(len(cols), -1, -1)
        )
        + ".",
        f"- Gold patch passes on our server for {len(gold_pass)} tasks; for the other {total - len(gold_pass)}, even the reference fix "
        "fails there, so no agent can resolve them there. Leaderboard agents were evaluated on their own machines.",
        "- Legend: ✅ resolved · ❌ failed (the patch did not pass the tests) · ⬜ empty patch · ⚠️ evaluation error · "
        "… not evaluated. In the `gold` column ✅ = the reference patch passes on our server.",
        "",
        "## Contents",
        "",
        *contents,
        "",
    ]
    (folder / "TABLES.md").write_text("\n".join(header + doc))
    print(f"{total} tasks, agents {', '.join(cols)} + {gold} → {folder}/TABLES.md")


if __name__ == "__main__":
    app()
