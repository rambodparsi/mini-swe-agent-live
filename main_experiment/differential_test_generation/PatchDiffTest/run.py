"""PatchDiffTest: differential test generation for pairs of patches (Design.md). Run from the repository root:

    python main_experiment/differential_test_generation/PatchDiffTest/run.py prepare
    python main_experiment/differential_test_generation/PatchDiffTest/run.py static
    python main_experiment/differential_test_generation/PatchDiffTest/run.py baseline --workers 4
    python main_experiment/differential_test_generation/PatchDiffTest/run.py generate --workers 4
    python main_experiment/differential_test_generation/PatchDiffTest/run.py validate --workers 4

`--only <instance_id>` (repeatable) limits a stage to some tasks; finished work is skipped unless `--force`.
"""

import logging
import sys
from pathlib import Path

import typer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from patchdifftest import stage1_prepare, stage2_static, stage3_baseline, stage4_generate, stage5_validate  # noqa: E402
from patchdifftest.common import MODULE, Config  # noqa: E402

import minisweagent  # noqa: E402,F401  (sets its logger to DEBUG on import, so it comes first)

logging.getLogger("minisweagent").setLevel(logging.WARNING)  # the panel shows the containers; keep mini's warnings
app = typer.Typer(add_completion=False)
CONFIG = typer.Option(MODULE / "config.yaml", "--config")
ONLY = typer.Option([], help="instance ids (default: the instances file of the config)")
WORKERS = typer.Option(None, help="parallel containers (default: workers in the config)")
FORCE = typer.Option(False, help="redo finished work")


@app.command()
def prepare(config: Path = CONFIG, only: list[str] = ONLY):
    """Stage 1: patches/ and pairs.csv."""
    stage1_prepare.run(Config.load(config, only))


@app.command()
def static(config: Path = CONFIG, only: list[str] = ONLY):
    """Stage 2: static_pairs.csv and changed_functions.csv."""
    stage2_static.run(Config.load(config, only))


@app.command()
def baseline(config: Path = CONFIG, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE):
    """Stage 3 (Docker): benchmark run, developer suite with traces, roles, targets."""
    cfg = Config.load(config, only)
    stage3_baseline.run(cfg, workers or cfg.workers, force)


@app.command()
def generate(config: Path = CONFIG, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE,
             prompts_only: bool = typer.Option(False, help="write the prompts without running the agent")):  # fmt: skip
    """Stage 4 (Docker + LLM): one agent run per pair."""
    cfg = Config.load(config, only)
    stage4_generate.run(cfg, workers or cfg.workers, force, prompts_only)


@app.command()
def validate(config: Path = CONFIG, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE):
    """Stage 5 (Docker): reruns, validity, marks, coverage, pair results."""
    cfg = Config.load(config, only)
    stage5_validate.run(cfg, workers or cfg.workers, force)


if __name__ == "__main__":
    app()
