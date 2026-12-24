"""PatchDiffTest: differential test generation for pairs of patches (Design.md). Run from the repository root:

    python main_experiment/differential_test_generation/PatchDiffTest/run.py new
    python main_experiment/differential_test_generation/PatchDiffTest/run.py prepare
    python main_experiment/differential_test_generation/PatchDiffTest/run.py static
    python main_experiment/differential_test_generation/PatchDiffTest/run.py baseline --workers 12
    python main_experiment/differential_test_generation/PatchDiffTest/run.py generate --workers 12
    python main_experiment/differential_test_generation/PatchDiffTest/run.py validate --workers 8
    python main_experiment/differential_test_generation/PatchDiffTest/run.py report

`new` makes the next run folder of the config's sample set (runs/<set>/run_<N>/); the other commands work on the
latest run of the set unless `--run` names one. `--only <instance_id>` (repeatable) limits a stage to some tasks;
finished work is skipped unless `--force`.
"""

import logging
import sys
from pathlib import Path

import typer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from patchdifftest import report as report_module  # noqa: E402
from patchdifftest import runs, stage1_prepare, stage2_static, stage3_baseline, stage4_generate, stage5_validate  # noqa: E402
from patchdifftest.common import MODULE  # noqa: E402

import minisweagent  # noqa: E402,F401  (sets its logger to DEBUG on import, so it comes first)

logging.getLogger("minisweagent").setLevel(logging.WARNING)  # the panel shows the containers; keep mini's warnings
app = typer.Typer(add_completion=False)
CONFIG = typer.Option(MODULE / "config.yaml", "--config")
RUN = typer.Option(None, "--run", help="run folder of the set, e.g. run_2 (default: the latest), or <set>/<run>")
ONLY = typer.Option([], help="instance ids (default: all tasks of the run)")
WORKERS = typer.Option(None, help="parallel containers (default: workers in the config)")
FORCE = typer.Option(False, help="redo finished work")


@app.command()
def new(config: Path = CONFIG,
        reuse_baseline: bool = typer.Option(None, "--reuse-baseline/--no-reuse-baseline",
                                            help="reuse stage 3 of an earlier run of the set without asking")):  # fmt: skip
    """Start the next run of the config's sample set (asks whether to reuse stage 3 when an earlier run allows it)."""
    runs.new_run(config, reuse_baseline)


@app.command()
def prepare(config: Path = CONFIG, run: str = RUN, only: list[str] = ONLY):
    """Stage 1: patches/ and pairs.csv."""
    cfg = runs.open_run(config, only, run)
    with runs.stage(cfg, "1"):
        stage1_prepare.run(cfg)


@app.command()
def static(config: Path = CONFIG, run: str = RUN, only: list[str] = ONLY):
    """Stage 2: static_pairs.csv and changed_functions.csv."""
    cfg = runs.open_run(config, only, run)
    with runs.stage(cfg, "2"):
        stage2_static.run(cfg)


@app.command()
def baseline(config: Path = CONFIG, run: str = RUN, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE):
    """Stage 3 (Docker): benchmark run, developer suite with traces, roles, targets."""
    cfg = runs.open_run(config, only, run)
    with runs.stage(cfg, "3") as info:
        info |= stage3_baseline.run(cfg, workers or cfg.workers, force)


@app.command()
def generate(config: Path = CONFIG, run: str = RUN, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE,
             prompts_only: bool = typer.Option(False, help="write the prompts without running the agent")):  # fmt: skip
    """Stage 4 (Docker + LLM): one agent run per pair."""
    cfg = runs.open_run(config, only, run)
    with runs.stage(cfg, "4") as info:
        info |= stage4_generate.run(cfg, workers or cfg.workers, force, prompts_only)


@app.command()
def validate(config: Path = CONFIG, run: str = RUN, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE):
    """Stage 5 (Docker): reruns, validity, marks, coverage, pair results."""
    cfg = runs.open_run(config, only, run)
    with runs.stage(cfg, "5") as info:
        info |= stage5_validate.run(cfg, workers or cfg.workers, force)


@app.command()
def report(config: Path = CONFIG, run: str = RUN):
    """SUMMARY.md and figures/ of the run: time, tokens and cost, results."""
    report_module.report(runs.open_run(config, None, run))


if __name__ == "__main__":
    app()
