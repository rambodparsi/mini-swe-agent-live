import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Submission:
    name: str
    preds: str  # a preds.json, or "gold" for the dataset's gold patches
    reference: str | None = None  # an earlier results.json to compare with (optional)


@dataclass
class Config:
    run_name: str
    dataset: Path
    output_dir: Path
    submissions: list[Submission]
    tasks: str | list[str] = "all"
    cache_dir: Path | None = None
    repair_stripped_context: bool = True
    drop_test_files: str = "overlapping"
    workers: int = 8
    cpus: float = 4
    memory: str = "16g"
    timeout_minutes: int = 150
    log_tail_lines: int = 200
    keep_full_log: bool = False
    split: str = "lite"
    source: dict = field(default_factory=dict)
    container_prefix: str = "spe"


def load_config(path: Path) -> Config:
    raw = yaml.safe_load(path.read_text())
    base = path.resolve().parent
    resolve = lambda p: (base / Path(p).expanduser()).resolve()
    tasks = raw.get("tasks", "all")
    cfg = Config(
        run_name=raw["run_name"],
        dataset=resolve(raw["dataset"]),
        split=raw.get("split", "lite"),
        output_dir=resolve(raw["output_dir"]),
        submissions=[
            Submission(
                s["name"],
                s["preds"] if s["preds"] == "gold" else str(resolve(s["preds"])),
                str(resolve(s["reference"])) if s.get("reference") else None,
            )
            for s in raw["submissions"]
        ],
        tasks=str(resolve(tasks)) if isinstance(tasks, str) and tasks != "all" else tasks,
        cache_dir=resolve(raw["cache_dir"]) if raw.get("cache_dir") else None,
        **{k: v for k, v in raw.get("normalize", {}).items()},
        **{k: v for k, v in raw.get("docker", {}).items()},
        **{k: v for k, v in raw.get("logs", {}).items()},
        source=raw,
    )
    cfg.cache_dir = cfg.cache_dir or cfg.output_dir / ".cache"
    return cfg


def load_tasks(cfg: Config, dataset_ids: list[str]) -> list[str]:
    if cfg.tasks == "all":
        return dataset_ids
    ids = cfg.tasks if isinstance(cfg.tasks, list) else [
        line.split("#")[0].strip() for line in Path(cfg.tasks).read_text().splitlines()
    ]
    ids = [i for i in ids if i]
    unknown = set(ids) - set(dataset_ids)
    assert not unknown, f"tasks not in the dataset: {sorted(unknown)}"
    return ids


def load_dataset(path: Path, split: str) -> dict[str, dict]:
    """A .jsonl file, or a local Hugging Face copy (folder) of SWE-bench-Live (needs the datasets package)."""
    if path.suffix == ".jsonl":
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    else:
        from datasets import load_dataset as hf_load

        rows = list(hf_load(str(path), split=split))
    return {r["instance_id"]: dict(r) for r in rows}
