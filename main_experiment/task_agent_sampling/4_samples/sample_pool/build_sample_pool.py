"""Part 4: one CSV per patch class from part 3, the pool to sample from.

Each file has the columns task_id, gold, mini, ami. A cell names the other patch(es) that this patch forms a pair of
the class with; an empty cell means the patch is in no pair of this class. Example: in Type-1.csv, gold = "ami" and
ami = "gold" means gold × ami is a Type-1 pair.

    python main_experiment/task_agent_sampling/4_samples/sample_pool/build_sample_pool.py      # from the repository root
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PAIRS = HERE.parents[1] / "3_patches/tables/pairs.csv"
PATCHES = ["gold", "mini", "ami"]
FILES = {"exact": "exact", "Type-1": "type1", "same change, other place": "same_change_other_place",
         "Type-2": "type2", "different": "different", "empty patch": "empty_patch"}


def main():
    pairs = pd.read_csv(PAIRS)
    order = pairs.instance_id.drop_duplicates().tolist()
    for cls, name in FILES.items():
        rows = {}
        for r in pairs[pairs["class"] == cls].itertuples():
            a, b = r.pair.split(" × ")
            row = rows.setdefault(r.instance_id, {p: [] for p in PATCHES})
            row[a].append(b)
            row[b].append(a)
        table = pd.DataFrame([{"task_id": t, **{p: " ".join(sorted(rows[t][p], key=PATCHES.index)) for p in PATCHES}}
                              for t in order if t in rows], columns=["task_id", *PATCHES])
        table.to_csv(HERE / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(table)} tasks, {int((pairs['class'] == cls).sum())} pairs")


if __name__ == "__main__":
    main()
