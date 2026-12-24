"""Stage 5, Validate (Docker): each submitted test file runs in a new pair container, ten times under the base commit,
Patch 1 and Patch 2, then once more under each patch with trace decorators on the targets. Writes tests.csv,
coverage.csv and pair_results.csv (Design.md, Section 5.5 and Figure 9)."""

import difflib
import json
import re
import threading
from collections import Counter

from patchdifftest.box import DockerBox, put_files, setup_pair
from patchdifftest.display import run_jobs
from patchdifftest.common import Config, apply, base_file, checkout, code_patch, pairs, patch_text, read_csv, write_csv
from patchdifftest.container.dt_validity import check
from patchdifftest.marks import marks
from patchdifftest.stage4_generate import pair_inputs
from patchdifftest.static import outline
from patchdifftest.traces import instrument, is_test

TOKEN = re.compile(r"\w+|[^\w\s]")


def traced_files(cfg: Config, repo, instance: str, pair: dict, targets: list[dict]) -> tuple[dict, dict]:
    """{"1"/"2": {file: instrumented source}} for the targets in each version, and {(file, start line, short name):
    function} to name the traced frames."""
    files, names = {}, {}
    for n, key in (("1", "patch_1"), ("2", "patch_2")):
        after = apply(repo, code_patch(patch_text(cfg, instance, pair[key]))) or {}
        files[n] = {}
        for path in sorted({t["file"] for t in targets}):
            source = after[path] if path in after else base_file(repo, path)
            wanted = [t["function"] for t in targets if t["file"] == path]
            if source:
                files[n][path] = instrument(source, wanted)[0]
                names |= {(path, f[1], f[0].split("::")[-1]): f[0] for f in outline(source) if f[0] in wanted}
    return files, names


def developer_tests(repo) -> list[tuple[str, list[str]]]:
    """(file::function, tokens) of every test function in the repository's test files at the base commit."""
    out = []
    for path in repo.rglob("*.py"):
        rel = str(path.relative_to(repo))
        if not is_test(rel) or ".git/" in rel:
            continue
        source = path.read_text(errors="replace")
        lines = source.splitlines()
        for name, start, end, _ in outline(source):
            if name.split("::")[-1].startswith("test"):
                out.append((f"{rel}::{name}", TOKEN.findall("\n".join(lines[start - 1 : end]))))
    return out


def most_similar(tokens: list[str], candidates: list[tuple[str, list[str]]]) -> tuple[str, float]:
    best, score, matcher = "", 0.0, difflib.SequenceMatcher(None, autojunk=False)
    matcher.set_seq2(tokens)
    for name, other in candidates:
        matcher.set_seq1(other)
        if matcher.real_quick_ratio() > score and matcher.quick_ratio() > score and (r := matcher.ratio()) > score:
            best, score = name, r
    return best, round(score, 3)


def summary(runs: list[dict], test: str) -> tuple[str, bool]:
    counts = Counter(r["outcomes"].get(test, "-") for r in runs)
    return (next(iter(counts)) if len(counts) == 1 else ",".join(f"{o}:{n}" for o, n in sorted(counts.items()))), len(counts) == 1  # fmt: skip


def validate(cfg: Config, row: dict, pair: dict, targets: list[dict], dev_tests: list) -> tuple[list[dict], list[dict], dict]:
    instance, folder = row["instance_id"], cfg.out("generation", row["instance_id"], pair["pair"])
    test_file = folder / "test_diff.py"
    result = json.loads((folder / "result.json").read_text())
    base = dict(instance_id=instance, pair=pair["pair"])
    if result["verdict"] == "no_difference":
        return [], [dict(base, target=f"{t['file']} - {t['function']}", reached=False) for t in targets], dict(result="no difference", reason="the agent reported NO_DIFFERENCE_FOUND")  # fmt: skip
    if result["verdict"] != "tests" or not test_file.exists():
        return [], [], dict(result="error", reason=f"no submitted test file ({result['verdict']}, {result['exit_status']})")
    inputs, repo = pair_inputs(cfg, row, pair), checkout(cfg, row)
    traced, names = traced_files(cfg, repo, instance, pair, targets)
    timeout = cfg.docker["test_timeout"] * (3 * cfg.reruns + 3)
    box = DockerBox(row["docker_image"], cfg.docker, timeout)
    try:
        setup_pair(box, row, inputs["diffs"], inputs["files"], inputs["test_dir"], inputs["runner"], inputs["project"],
                   cfg.docker["test_timeout"])  # fmt: skip
        box.put(test_file, "/work/test_diff.py")
        for n, files in traced.items():
            put_files(box, files, f"/difftest/traced/{n}")
        box.execute(f"difftest --runs {cfg.reruns} --json /difftest/out/runs.json > /difftest/out/runs.txt 2>&1", timeout=timeout, cwd="/work")  # fmt: skip
        box.execute("difftest --versions 1,2 --trace --json /difftest/out/traced.json > /dev/null 2>&1", timeout=timeout, cwd="/work")  # fmt: skip
        box.get("/difftest/out/runs.json", folder / "validation.json")
        box.get("/difftest/out/runs.txt", folder / "validation.txt")
        box.get("/difftest/out/traced.json", folder / "traced.json")
    finally:
        box.cleanup()
    data = json.loads((folder / "validation.json").read_text())
    reached = set()
    for runs in json.loads((folder / "traced.json").read_text())["versions"].values():
        for stack in (s for r in runs for s in r["stacks"]):
            if any("test_difftest.py" in f[0] for f in stack[:-1]):
                path, line, name = stack[-1][0].removeprefix("/testbed/"), stack[-1][1], stack[-1][2]
                reached.add((path, names.get((path, line, name), name)))
    source = test_file.read_text(errors="replace")
    functions = outline(source)
    findings = check(source, inputs["project"])
    tests = []
    for test in data["tests"]:
        short = test.split("::", 1)[1].replace("::", ".") if "::" in test else test
        span = next((f for f in functions if f[0].replace("::", ".") == short.split("[")[0]), None)
        flags = sorted({f["rule"] for f in findings if span is None or span[1] <= f["line"] <= span[2] or not any(g[1] <= f["line"] <= g[2] for g in functions)})  # fmt: skip
        (o_base, s_base), (o1, s1), (o2, s2) = (summary(data["versions"][v], test) for v in ("base", "1", "2"))
        differs = s1 and s2 and o1 != o2
        first = {v: data["versions"][v][0] for v in ("1", "2")}
        test_marks = marks(o1, first["1"]["details"].get(test, {}), o2, first["2"]["details"].get(test, {}), inputs["project"]) if differs else []  # fmt: skip
        lines = source.splitlines()[span[1] - 1 : span[2]] if span else []
        similar, score = most_similar(TOKEN.findall("\n".join(lines)), dev_tests) if lines else ("", 0.0)
        tests.append(dict(base, test=test, outcome_base=o_base, outcome_patch_1=o1, outcome_patch_2=o2, stable_base=s_base,
                          stable_patch_1=s1, stable_patch_2=s2, differs=differs, flags=" ".join(flags),
                          marks=" ".join(test_marks), similar_developer_test=similar, similarity=score,
                          reused=score >= cfg.reuse_threshold))  # fmt: skip
    coverage = [dict(base, target=f"{t['file']} - {t['function']}", reached=(t["file"], t["function"]) in reached) for t in targets]  # fmt: skip
    differing = [t for t in tests if t["differs"]]
    if not tests:
        outcome = dict(result="error", reason="no test ran under either patch")
    elif not differing:
        outcome = dict(result="no difference", reason="no stable test differs between Patch 1 and Patch 2")
    elif all(t["flags"] for t in differing):
        outcome = dict(result="flagged difference only", reason=f"{len(differing)} differing tests, all flagged")
    else:
        outcome = dict(result="valid difference", reason=f"{sum(not t['flags'] for t in differing)} of {len(differing)} differing tests valid")  # fmt: skip
    return tests, coverage, outcome


def run(cfg: Config, workers: int, force: bool = False) -> None:
    rows = cfg.rows()
    roles = {(r["instance_id"], r["pair"]): r["role"] for r in read_csv(cfg.out("roles.csv"))}
    targets = read_csv(cfg.out("targets.csv"))
    folder = lambda p: cfg.out("generation", p["instance_id"], p["pair"])  # noqa: E731
    generated = [p for p in pairs(cfg) if (folder(p) / "result.json").exists()]
    todo = [p for p in generated if force or not (folder(p) / "validated.json").exists()]
    dev_cache, lock = {}, threading.Lock()

    def one(p):
        with lock:
            if p["instance_id"] not in dev_cache:
                dev_cache[p["instance_id"]] = developer_tests(checkout(cfg, rows[p["instance_id"]]))
        mine = [t for t in targets if t["instance_id"] == p["instance_id"] and t["pair"] == p["pair"]]
        tests, coverage, outcome = validate(cfg, rows[p["instance_id"]], p, mine, dev_cache[p["instance_id"]])
        (folder(p) / "validated.json").write_text(json.dumps(dict(tests=tests, coverage=coverage, outcome=outcome), indent=2))
        return outcome["result"]

    jobs = [(p["instance_id"], p["pair"], lambda p=p: one(p)) for p in todo]
    run_jobs("stage 5", jobs, workers, len(generated) - len(todo), cfg.out("errors_stage5.txt"))
    tests, coverage, results = [], [], []
    every = read_csv(cfg.out("pairs.csv"))  # the summary covers every validated pair, also after --only
    for p in (p for p in every if (folder(p) / "validated.json").exists()):
        v = json.loads((folder(p) / "validated.json").read_text())
        tests += v["tests"]
        coverage += v["coverage"]
        results.append(dict(instance_id=p["instance_id"], pair=p["pair"], role=roles[(p["instance_id"], p["pair"])], **v["outcome"]))  # fmt: skip
    write_csv(cfg.out("tests.csv"), tests, ["instance_id", "pair", "test", "outcome_base", "outcome_patch_1",
                                            "outcome_patch_2", "stable_base", "stable_patch_1", "stable_patch_2",
                                            "differs", "flags", "marks", "similar_developer_test", "similarity",
                                            "reused"])  # fmt: skip
    write_csv(cfg.out("coverage.csv"), coverage, ["instance_id", "pair", "target", "reached"])
    write_csv(cfg.out("pair_results.csv"), results, ["instance_id", "pair", "role", "result", "reason"])
    print(f"stage 5: {len(results)} of {len(every)} pairs validated: {dict(Counter(r['result'] for r in results))}")
