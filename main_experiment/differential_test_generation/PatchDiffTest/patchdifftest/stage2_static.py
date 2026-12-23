"""Stage 2, Static check: which pairs are identical (exact or Type-1) and which functions each patch adds, modifies or
deletes. Writes static_pairs.csv and changed_functions.csv. Reads the base files from a shallow clone of base_commit."""

from patchdifftest.common import PATCHES, Config, apply, base_file, checkout, pairs, patch_text, split_diff, write_csv
from patchdifftest.static import changed_functions, identical


def run(cfg: Config) -> None:
    rows, functions, problems = cfg.rows(), [], []
    static = [dict(instance_id=p["instance_id"], pair=p["pair"],
                   identical=identical(*(patch_text(cfg, p["instance_id"], x) for x in p["pair"].split("__"))))
              for p in pairs(cfg)]  # fmt: skip
    for instance in sorted({p["instance_id"] for p in static}):
        repo = checkout(cfg, rows[instance])
        for name in PATCHES:
            patch = patch_text(cfg, instance, name)
            after = apply(repo, patch)
            if after is None:
                problems.append(f"{instance} {name}: patch does not apply to base_commit")
                continue
            before = {f: base_file(repo, f) for f in split_diff(patch)}
            functions += [dict(instance_id=instance, patch=name, **f) for f in changed_functions(patch, before, after)]
    write_csv(cfg.out("static_pairs.csv"), static, ["instance_id", "pair", "identical"])
    write_csv(cfg.out("changed_functions.csv"), functions, ["instance_id", "patch", "file", "function", "change"])
    cfg.out("stage2_problems.txt").write_text("".join(p + "\n" for p in problems))
    n = sum(s["identical"] for s in static)
    print(f"stage 2: {n} of {len(static)} pairs identical, {len(functions)} changed functions, {len(problems)} problems")
