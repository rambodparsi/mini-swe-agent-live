"""Three-level analysis of SWE-bench-Live lite and the agents in agent_runs/: plots, tables and a README per analysis.

python -m minilab.scripts.tasks_agents_analysis                 # all 34 analyses → tasks_agents_analysis/
python -m minilab.scripts.tasks_agents_analysis --only 1.3 3.6  # just these

Output: tasks_agents_analysis/{tasks_analysis,agents_analysis,tasks_agents_analysis}/<id>_<name>/ with README.md
(question, reason, method, figures, result, tables with how-to-read notes), the figures (PNG) and every table (CSV).
Text lives in minilab/tasks_agents/analyses.yaml, layout in minilab/tasks_agents/README.md.j2.
Needs: pip install -e '.[analysis]' (pandas, matplotlib, scipy, statsmodels, scikit-learn).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import typer
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from minilab.tasks_agents import agents, tasks, tasks_agents
from minilab.tasks_agents.data import AGENTS, load

app = typer.Typer(add_completion=False)
HERE = Path(__file__).parents[1] / "tasks_agents"
LEVELS = {
    "1": ("tasks_analysis", tasks.ANALYSES),
    "2": ("agents_analysis", agents.ANALYSES),
    "3": ("tasks_agents_analysis", tasks_agents.ANALYSES),
}
ROWS = 30


def cell(value, column: str, row) -> str:
    if column == "instance_id" and isinstance(row.get("link"), str):
        return f"[{value}]({row['link']})"
    if isinstance(value, (bool, np.bool_)):
        return "✓" if value else "✗"
    if isinstance(value, (float, np.floating)):
        return (
            ""
            if np.isnan(value)
            else f"{value:.3g}"
            if abs(value) < 1e-3 and value
            else f"{value:,.2f}".rstrip("0").rstrip(".")
        )
    return str(value).replace("|", "\\|").replace("\n", " ")


def markdown(df: pd.DataFrame) -> str:
    cols = [c for c in df.columns if c != "link"]
    lines = ["| " + " | ".join(str(c).replace("_", " ") for c in cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(cell(row[c], c, row) for c in cols) + " |" for _, row in df.head(ROWS).iterrows()]
    return "\n".join(lines)


def render(env: Environment, text, values: dict) -> str:
    return env.from_string(str(text or "")).render(**values).strip()


def run_one(aid: str, spec: dict, func, data, out: Path, env: Environment, refs: dict) -> dict:
    folder = out / LEVELS[aid.split(".")[0]][0] / spec["folder"]
    folder.mkdir(parents=True, exist_ok=True)
    result = func(data, folder)
    values = result["values"] | {"agents": AGENTS}
    tables = []
    for name, df in result["tables"].items():
        df.to_csv(folder / f"{name}.csv", index=False)
        text = spec["tables"][name]
        tables.append(dict(file=f"{name}.csv", markdown=markdown(df), rows=len(df), shown=min(len(df), ROWS),
                           **{k: render(env, v, values) for k, v in text.items()}))  # fmt: skip
    figures = [
        dict(file=f, **{k: render(env, v, values) for k, v in text.items()}) for f, text in spec["figures"].items()
    ]
    missing = [f["file"] for f in figures if not (folder / f["file"]).exists()]
    assert not missing, f"{aid}: figures not drawn: {missing}"
    page = {
        k: render(env, spec.get(k), values)
        for k in ["title", "question", "why", "method", "result", "caveats", "answer"]
    }
    page |= dict(
        id=aid,
        level=LEVELS[aid.split(".")[0]][0],
        figures=figures,
        tables=tables,
        refs=[refs[r] for r in spec.get("refs", [])],
    )
    (folder / "README.md").write_text(env.get_template("README.md.j2").render(**page))
    typer.echo(f"{aid:5} {spec['folder']}: {len(figures)} figures, {len(tables)} tables")
    return page | {"folder": spec["folder"]}


@app.command()
def main(
    root: Path = typer.Option(Path("."), help="repository root (dataset/, task_analysis/, agent_runs/, patch_diff/)"),
    out: Path = typer.Option(Path("tasks_agents_analysis"), help="output folder"),
    only: list[str] = typer.Option(None, help="analysis ids to run, e.g. --only 1.3 --only 3.6"),
):
    text = yaml.safe_load((HERE / "analyses.yaml").read_text())
    env = Environment(loader=FileSystemLoader(HERE), undefined=StrictUndefined, keep_trailing_newline=True)
    env.filters["pct"] = lambda v, d=0: f"{v:.{d}f}%"
    data = load(root)
    pages = []
    for _, analyses in LEVELS.values():
        for aid, func in analyses.items():
            if not only or aid in only:
                pages.append(run_one(aid, text["analyses"][aid], func, data, out, env, text["references"]))
    if not only:
        for level, (name, _) in LEVELS.items():
            level_pages = [p for p in pages if p["id"].split(".")[0] == level]
            (out / name).mkdir(parents=True, exist_ok=True)
            (out / name / "README.md").write_text(
                env.get_template("LEVEL.md.j2").render(level=text["levels"][level], pages=level_pages)
            )
        (out / "README.md").write_text(env.get_template("INDEX.md.j2").render(levels=text["levels"], names={k: v[0] for k, v in LEVELS.items()},
                                       pages=pages, agents=AGENTS, data=data, caveats=render(env, text["caveats"], {})))  # fmt: skip


if __name__ == "__main__":
    app()
