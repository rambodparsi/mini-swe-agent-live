"""Stage 1, Prepare: the gold patch and the normalized agent patches of each task, and the three pairs with their
Patch 1 / Patch 2 order. Writes patches/<instance_id>/<patch>.diff and pairs.csv."""

import json
import random

from patchdifftest.common import PAIRS, Config, write_csv
from patchdifftest.normalize import normalize


def run(cfg: Config) -> None:
    preds = {name: json.loads(a["preds"].read_text()) for name, a in cfg.agents.items()}
    rows = []
    for instance, row in sorted(cfg.rows().items()):
        folder = cfg.out("patches", instance)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "gold.diff").write_text(row["patch"])
        info = {}
        for name, agent in cfg.agents.items():
            raw = (preds[name].get(instance) or {}).get("model_patch") or ""
            patch, info[name] = normalize(raw, row["test_patch"], agent["repair_context"], agent["drop_test_patch_files"])
            (folder / f"{name}.diff").write_text(patch)
        (folder / "normalization.json").write_text(json.dumps(info, indent=2))
        for a, b in PAIRS:
            order = [a, b]
            random.Random(f"{cfg.seed}:{instance}:{a}__{b}").shuffle(order)
            rows.append(dict(instance_id=instance, pair=f"{a}__{b}", patch_1=order[0], patch_2=order[1]))
    write_csv(cfg.out("pairs.csv"), rows, ["instance_id", "pair", "patch_1", "patch_2"])
    print(f"stage 1: {len(rows) // 3} tasks, {len(rows)} pairs -> {cfg.out('pairs.csv')}")
