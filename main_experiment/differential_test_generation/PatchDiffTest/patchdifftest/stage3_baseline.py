"""Stage 3, Baseline runs (Docker): 3a the benchmark tests of each patch; 3b the developer suite on the base commit and
with each patch, with call tracing. Writes benchmark.csv, roles.csv, targets.csv, devsuite/, developer_differences.csv
and benchmark_tests.csv."""

import gzip
import json
import re
import shlex
import time
from pathlib import Path

from patchdifftest.box import APPLY, DockerBox, check, put_files, start
from patchdifftest.common import (PATCHES, Config, apply, base_file, checkout, code_patch, pairs, patch_text, read_csv,
                                  write_csv)  # fmt: skip
from patchdifftest.display import run_jobs
from patchdifftest.traces import clean, entry_points, full_name, instrument, rank_targets, test_dir, test_source

ANSI = re.compile(r"\x1b\[[0-9;]*m")
STATUSES = ("PASSED", "FAILED", "SKIPPED", "ERROR", "XFAIL")
ENV = "export DT_OUT=/difftest/out PYTEST_PLUGINS=dt_plugin UV_NO_SYNC=1 PYTHONPATH=/difftest${PYTHONPATH:+:$PYTHONPATH}; "


def parse_pytest_log(log: str) -> dict[str, str]:
    """SWE-bench's pytest log parser: {test: status} from the -rA summary lines."""
    out = {}
    for line in ANSI.sub("", log).splitlines():
        if line.startswith(STATUSES):
            parts = (line.replace(" - ", " ") if line.startswith("FAILED") else line).split()
            if len(parts) > 1:
                out[parts[1]] = parts[0]
    return out


def benchmark_run(cfg: Config, row: dict, name: str) -> dict:
    """3a: the patch and test_patch applied, rebuild_cmds, then test_cmds; passed when every FAIL_TO_PASS and
    PASS_TO_PASS test passes (PASSED or XFAIL), as in the SWE-bench-Live evaluation."""
    timeout, patch = cfg.docker["suite_timeout"], patch_text(cfg, row["instance_id"], name)
    box, log, applied = DockerBox(row["docker_image"], cfg.docker, timeout), "", True
    try:
        put_files(box, {"patch.diff": patch, "test_patch.diff": row["test_patch"]}, "/tmp/pdt")
        for diff, text in (("patch.diff", patch), ("test_patch.diff", row["test_patch"])):
            if text.strip():
                applied &= box.execute(APPLY.format(diff=f"/tmp/pdt/{diff}"), timeout=600)["returncode"] == 0
        for c in row["rebuild_cmds"]:
            box.execute(c, timeout=timeout)
        for c in row["test_cmds"]:
            start = time.time()
            log += box.execute(c, timeout=timeout)["output"] + "\n"
            if time.time() - start >= timeout - 60:  # unfinished tests would count as failed: no result, retried
                raise RuntimeError(f"the benchmark run of {name} reached the time limit ({timeout} s)")
    finally:
        box.cleanup()
    folder = cfg.out("benchmark", row["instance_id"])
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.log").write_text("\n".join(log.splitlines()[-2000:]) + "\n")
    status = parse_pytest_log(log)
    failed = [t for t in row["FAIL_TO_PASS"] + row["PASS_TO_PASS"] if status.get(t) not in ("PASSED", "XFAIL")]
    return dict(instance_id=row["instance_id"], patch=name, passed=applied and not failed, applied=applied,
                failed_tests=json.dumps(failed))  # fmt: skip


def recover_outcomes(out: Path) -> bool:
    """When pytest was killed before its session ended, builds outcomes.json and details.json from the outcomes the
    plugin appended test by test. Returns whether that was needed."""
    partial = out / "outcomes.partial.jsonl"
    lines = [json.loads(x) for x in partial.read_text().splitlines() if x.strip()] if partial.exists() else []
    partial.unlink(missing_ok=True)
    if (out / "outcomes.json").exists() or not lines:
        return False
    (out / "outcomes.json").write_text(json.dumps({x["id"]: x["outcome"] for x in lines}, indent=0, sort_keys=True))
    details = {x["id"]: x["detail"] for x in lines if x["detail"]}
    (out / "details.json").write_text(json.dumps(details, indent=0, sort_keys=True))
    return True


def suite_run(cfg: Config, row: dict, repo, name: str, functions: list[dict]) -> dict:
    """3b: the developer suite (test_cmds, no test_patch) on the base commit (name "base") or with one patch's code
    files applied; each function the patch adds or modifies gets PatchDiff's trace decorator."""
    patch = code_patch(patch_text(cfg, row["instance_id"], name)) if name != "base" else ""
    after = apply(repo, patch) or {}
    names = {}
    for f in functions:
        if f["patch"] == name and f["change"] != "deleted":
            names.setdefault(f["file"], []).append(f["function"])
    instrumented = {path: instrument(after[path], fs) for path, fs in names.items() if after.get(path)}
    timeout, start_time = cfg.docker["suite_timeout"], time.time()
    box, out = DockerBox(row["docker_image"], cfg.docker, timeout), cfg.out("devsuite", row["instance_id"], name)
    try:
        start(box, row, timeout)
        if patch.strip():
            put_files(box, {"patch.diff": patch}, "/tmp/pdt")
            check(box.execute(APPLY.format(diff="/tmp/pdt/patch.diff"), timeout=600), f"{name} patch")
        put_files(box, {p: s for p, (s, _) in instrumented.items()}, "/testbed")
        box.execute("chmod -R a+rwX /difftest", cwd="/")
        box.disconnect()
        # at the time limit pytest gets SIGINT and still writes its outcomes; KILL follows 5 minutes later
        per_test = f"export DT_TEST_TIMEOUT={cfg.docker.get('suite_test_timeout', 0)}; "
        limited = lambda c: f"{ENV}{per_test}timeout -s INT -k 300 {timeout} bash -c {shlex.quote(c)}"  # noqa: E731
        output = "".join(box.execute(limited(c), timeout=timeout + 900)["output"] + "\n" for c in row["test_cmds"])
        out.mkdir(parents=True, exist_ok=True)
        box.get("/difftest/out/.", out)
    finally:
        box.cleanup()
    (out / "run_output.txt").write_text("\n".join(output.splitlines()[-300:]) + "\n")
    killed = recover_outcomes(out)
    if not (out / "outcomes.json").exists():  # no test finished (or cancelled): no result, so the job is retried
        raise RuntimeError(f"the developer suite of {name} ended without outcomes; see {out / 'run_output.txt'}")
    raw = [json.loads(x) for f in out.glob("traces.*.jsonl") for x in f.read_text().splitlines()]
    for f in [*out.glob("traces.*.jsonl"), *out.glob("modules.*.txt")]:
        f.unlink()
    traces = clean(raw, "/testbed", {f"/testbed/{p}": ins for p, (_, ins) in instrumented.items()})
    (out / "traces.json.gz").write_bytes(gzip.compress(json.dumps(traces).encode()))
    outcomes = json.loads((out / "outcomes.json").read_text())
    session = json.loads((out / "session.json").read_text()) if (out / "session.json").exists() else {}
    meta = dict(instance_id=row["instance_id"], version=name, tests=len(outcomes), traces=len(traces),
                functions=sum(map(len, names.values())), seconds=round(time.time() - start_time),
                interrupted=killed or session.get("exitstatus") == 2, killed=killed)  # fmt: skip
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def load_version(cfg: Config, instance: str, name: str) -> tuple[dict, list]:
    out = cfg.out("devsuite", instance, name)
    outcomes = json.loads((out / "outcomes.json").read_text()) if (out / "outcomes.json").exists() else {}
    return outcomes, json.loads(gzip.decompress((out / "traces.json.gz").read_bytes()))


def pair_targets(cfg: Config, repo, instance: str, pair: dict, functions: list[dict]) -> tuple[list[dict], dict]:
    """Targets of a pair (traces.rank_targets: varied entry points first, at most max_targets) and the prompt context
    (test folder, example test and traces per target)."""
    sides, found, reached, stacks = (pair["patch_1"], pair["patch_2"]), {}, {}, []
    for side, name in enumerate(sides, 1):
        after = apply(repo, code_patch(patch_text(cfg, instance, name))) or {}
        read = lambda p, a=after: a[p] if p in a else base_file(repo, p)  # noqa: E731
        traces = load_version(cfg, instance, name)[1]
        stacks += traces
        for api, ep in entry_points(traces, read).items():
            entry = found.setdefault(api, dict(file=api[0], function=api[1], length=ep["length"], sides=set(),
                                               test=ep["test"], reaches=ep["reaches"], traces={}))  # fmt: skip
            entry["sides"].add(side)
            entry["traces"][side] = ep["trace"]
            if ep["length"] < entry["length"]:
                entry.update(length=ep["length"], test=ep["test"], reaches=ep["reaches"])
        reached[side] = {(s[-1][0], full_name(read(s[-1][0]), s[-1][1], s[-1][2])) for s in traces}
    unreached = []
    for side, name in enumerate(sides, 1):
        for f in functions:
            key = (f["file"], f["function"])
            if f["patch"] == name and f["change"] != "deleted" and key not in reached.get(side, set()) and key not in found:
                same = [t for t in unreached if (t["file"], t["function"]) == key]
                if same:
                    same[0]["sides"].add(side)
                else:
                    unreached.append(dict(file=f["file"], function=f["function"], length=None, sides={side}, test=None,
                                          reaches=key, traces={}))  # fmt: skip
    ranked = rank_targets(list(found.values()), unreached, cfg.max_targets, cfg.max_entry_points_per_function)
    targets, context = [], []
    for rank, t in enumerate(ranked, 1):
        which = "both" if t["sides"] == {1, 2} else f"patch_{min(t['sides'])}"
        targets.append(dict(instance_id=instance, pair=pair["pair"], rank=rank, file=t["file"], function=t["function"],
                            patch=which, trace_length=t["length"] if t["length"] is not None else "",
                            reached_by_developer_tests=t["test"] is not None, reaches=" - ".join(t["reaches"])))  # fmt: skip
        example = None
        if t["test"]:
            example = dict(file=t["test"][0], function=t["test"][1], code=test_source(base_file(repo, t["test"][0]), t["test"][1]))  # fmt: skip
        context.append(dict(rank=rank, file=t["file"], function=t["function"], reaches=" - ".join(t["reaches"]), example=example,
                            trace_1=t["traces"].get(1), trace_2=t["traces"].get(2)))  # fmt: skip
    base_ids = list(load_version(cfg, instance, "base")[0])
    return targets, dict(test_dir=test_dir(stacks, base_ids), targets=context)


def benchmark_result(cfg: Config, instance: str, name: str) -> dict | None:
    path = cfg.out("benchmark", instance, f"{name}.json")
    return json.loads(path.read_text()) if path.exists() else None


def exclude_environment_failures(results: list[dict]) -> list[dict]:
    """Benchmark tests that fail under the gold patch in this run fail for reasons of the environment (a date, a
    service, a dependency), not of a patch: as in SWE-bench, which keeps only tests that pass with the gold patch, they
    are left out of the pass check of all three patches of the task."""
    gold = set(json.loads(next(r for r in results if r["patch"] == "gold")["failed_tests"]))
    out = []
    for r in results:
        failed = [t for t in json.loads(r["failed_tests"]) if t not in gold]
        out.append(dict(r, passed=str(r.get("applied", True)) == "True" and not failed, failed_tests=json.dumps(failed),
                        excluded_tests=json.dumps(sorted(gold))))  # fmt: skip
    return out


def run(cfg: Config, workers: int, force: bool = False) -> dict:
    """One job per container run: three benchmark runs and four developer-suite runs per task."""
    rows, all_pairs = cfg.rows(), pairs(cfg)
    functions = read_csv(cfg.out("changed_functions.csv"))
    static = {(s["instance_id"], s["pair"]): s["identical"] == "True" for s in read_csv(cfg.out("static_pairs.csv"))}
    jobs, skipped = [], 0

    def bench(instance, name):
        result = benchmark_run(cfg, rows[instance], name)
        failed = json.loads(result["failed_tests"])
        if name == "gold" and len(failed) > cfg.max_gold_failures:  # a broken environment, not a few dated tests
            raise RuntimeError(f"{len(failed)} benchmark tests failed under the gold patch (more than "
                               f"max_gold_failures={cfg.max_gold_failures}); the run is retried next time")  # fmt: skip
        cfg.out("benchmark", instance, f"{name}.json").write_text(json.dumps(result, indent=2))
        return "passed" if result["passed"] else "failed"

    def suite(instance, name):
        funcs = [f for f in functions if f["instance_id"] == instance]
        meta = suite_run(cfg, rows[instance], checkout(cfg, rows[instance]), name, funcs)
        return "suite ran" if meta["tests"] else "suite: no tests"

    for instance in sorted({p["instance_id"] for p in all_pairs}):
        for name in PATCHES:
            if force or benchmark_result(cfg, instance, name) is None:
                jobs.append((instance, f"benchmark {name}", lambda i=instance, n=name: bench(i, n)))
            else:
                skipped += 1
        for name in ("base", *PATCHES):
            if force or not cfg.out("devsuite", instance, name, "meta.json").exists():
                jobs.append((instance, f"suite {name}", lambda i=instance, n=name: suite(i, n)))
            else:
                skipped += 1
    counts = run_jobs(cfg, "3", jobs, workers, skipped)
    every = read_csv(cfg.out("pairs.csv"))  # the summary covers every task, also after --only
    summarize(cfg, cfg.rows({p["instance_id"] for p in every}), every, functions, static)
    return counts


def summarize(cfg: Config, rows: dict, all_pairs: list[dict], functions: list[dict], static: dict) -> None:
    bench, roles, targets, diffs, bench_tests, incomplete = [], [], [], [], [], []
    for instance in sorted({p["instance_id"] for p in all_pairs}):
        results = [benchmark_result(cfg, instance, name) for name in PATCHES]
        if None not in results:
            results = exclude_environment_failures(results)
        if None in results or not all(cfg.out("devsuite", instance, v, "meta.json").exists() for v in ("base", *PATCHES)):
            incomplete.append(instance)
            continue
        row, repo = rows[instance], checkout(cfg, rows[instance])
        bench += results
        passed = {r["patch"]: r["passed"] for r in results}
        outcome_class = {2: "both pass", 1: "one passes", 0: "none pass"}[passed["mini"] + passed["ami"]]
        outcomes = {v: load_version(cfg, instance, v)[0] for v in ("base", *PATCHES)}
        at_base = {t.split(" ")[0] for t in outcomes["base"]}
        bench_tests += [dict(instance_id=instance, test=t, list=lst, exists_at_base=t in at_base)
                        for lst in ("FAIL_TO_PASS", "PASS_TO_PASS") for t in row[lst]]  # fmt: skip
        funcs = [f for f in functions if f["instance_id"] == instance]
        for pair in (p for p in all_pairs if p["instance_id"] == instance):
            a, b = pair["patch_1"], pair["patch_2"]
            role = "negative control" if static[(instance, pair["pair"])] else {
                (True, True): "pass × pass", (False, False): "fail × fail"}.get((passed[a], passed[b]), "pass × fail")
            roles.append(dict(instance_id=instance, pair=pair["pair"], role=role, outcome_class=outcome_class))
            pair_rows, context = pair_targets(cfg, repo, instance, pair, funcs)
            targets += pair_rows
            folder = cfg.out("devsuite", instance, pair["pair"])
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "context.json").write_text(json.dumps(context, indent=2))
            diffs += [dict(instance_id=instance, pair=pair["pair"], test=t, outcome_base=outcomes["base"].get(t, ""),
                           outcome_patch_1=outcomes[a][t], outcome_patch_2=outcomes[b][t])
                      for t in sorted(set(outcomes[a]) & set(outcomes[b])) if outcomes[a][t] != outcomes[b][t]]  # fmt: skip
    write_csv(cfg.out("benchmark.csv"), bench, ["instance_id", "patch", "passed", "failed_tests", "excluded_tests"])
    write_csv(cfg.out("roles.csv"), roles, ["instance_id", "pair", "role", "outcome_class"])
    write_csv(cfg.out("targets.csv"), targets, ["instance_id", "pair", "rank", "file", "function", "patch",
                                                "trace_length", "reached_by_developer_tests", "reaches"])  # fmt: skip
    write_csv(cfg.out("developer_differences.csv"), diffs, ["instance_id", "pair", "test", "outcome_base",
                                                             "outcome_patch_1", "outcome_patch_2"])  # fmt: skip
    write_csv(cfg.out("benchmark_tests.csv"), bench_tests, ["instance_id", "test", "list", "exists_at_base"])
    print(f"stage 3: {len(roles)} pairs, {len(targets)} targets, {len(diffs)} developer tests that differ")
    if incomplete:
        print(f"stage 3: {len(incomplete)} tasks have unfinished runs and are left out: {' '.join(incomplete)}")
