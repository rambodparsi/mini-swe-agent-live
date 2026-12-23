"""PatchDiffTest: differential test generation for pairs of patches (Design.md). Run from the repository root:

    python main_experiment/differential_test_generation/PatchDiffTest/run.py prepare
    python main_experiment/differential_test_generation/PatchDiffTest/run.py static
    python main_experiment/differential_test_generation/PatchDiffTest/run.py baseline --workers 4
    python main_experiment/differential_test_generation/PatchDiffTest/run.py generate --workers 4
    python main_experiment/differential_test_generation/PatchDiffTest/run.py validate --workers 4

`--only <instance_id>` (repeatable) limits a stage to some tasks; finished work is skipped unless `--force`.
"""

import sys
from pathlib import Path

import typer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from patchdifftest import stage1_prepare, stage2_static, stage3_baseline, stage4_generate, stage5_validate  # noqa: E402
from patchdifftest.common import MODULE, Config  # noqa: E402

app = typer.Typer(add_completion=False)
CONFIG = typer.Option(MODULE / "config.yaml", "--config")
ONLY = typer.Option([], help="instance ids (default: the instances file of the config)")
WORKERS = typer.Option(1, help="tasks or pairs in parallel")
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
    stage3_baseline.run(Config.load(config, only), workers, force)


@app.command()
def generate(config: Path = CONFIG, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE,
             prompts_only: bool = typer.Option(False, help="write the prompts without running the agent")):  # fmt: skip
    """Stage 4 (Docker + LLM): one agent run per pair."""
    stage4_generate.run(Config.load(config, only), workers, force, prompts_only)


@app.command()
def validate(config: Path = CONFIG, only: list[str] = ONLY, workers: int = WORKERS, force: bool = FORCE):
    """Stage 5 (Docker): reruns, validity, marks, coverage, pair results."""
    stage5_validate.run(Config.load(config, only), workers, force)


if __name__ == "__main__":
    app()
