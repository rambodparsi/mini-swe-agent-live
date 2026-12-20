"""Evaluate one patch in the task's Docker image, step for step as SWE-bench-Live evaluation/evaluation.py (afac77f)
with RepoLaunch (c4b623d): test_patch first, then the patch, both with `git apply --reject --whitespace=nowarn` in
/testbed; rebuild_cmds and test_cmds in an interactive bash; the test log is testlog.out. Unlike the original, the exit
code and output of each `git apply` are recorded."""
import gzip
import hashlib
import json
import re
import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from swe_patch_evaluator.grade import grade, parse_pytest, reason

APPLY = (
    "cd /testbed && git apply --reject --whitespace=nowarn /tmp/spe/{name}.diff > /tmp/spe/{name}.out 2>&1;"
    " echo $? > /tmp/spe/{name}.rc"
)


@dataclass
class Job:
    submission: str
    instance: dict
    patch: str  # after normalization
    task_dir: Path


def image_of(instance: dict) -> str:
    return instance.get("docker_image") or "starryzhang/sweb.eval.x86_64." + instance["instance_id"].replace(
        "__", "_1776_"
    ).lower()


def docker(*args: str, timeout: float | None = None, input: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, input=input,
                          errors="replace")


def apply_state(rc: str, out: str) -> str:
    if rc.strip() == "0":
        return "ok"
    if re.search(r"corrupt patch|No valid patches|patch fragment without header|garbage", out):
        return "corrupt"
    if "Rejected hunk" in out or "patch failed" in out or "does not apply" in out:
        return "rejected_hunks"
    return "failed"


def cache_key(job: Job, cfg) -> str:
    i = job.instance
    parts = [image_of(i), i["test_patch"], job.patch, i.get("rebuild_cmds"), i["test_cmds"], cfg.cpus, cfg.memory,
             cfg.timeout_minutes]
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def run_container(job: Job, cfg, phase) -> dict:
    """Raw outcome of one evaluation: apply results, test status, log, timing. Raises on Docker errors."""
    i = job.instance
    name = f"{cfg.container_prefix}-{re.sub(r'[^a-zA-Z0-9_.-]', '-', i['instance_id'])}-{uuid.uuid4().hex[:4]}"
    rebuild = " ; ".join(i.get("rebuild_cmds") or [])
    test_cmd = " ; ".join(i["test_cmds"])
    script = (f"cd /testbed\n{rebuild}\n" if rebuild.strip() else "cd /testbed\n") + (
        f"cat > run_test.sh <<'CC_PROMPT'\n{test_cmd}\nCC_PROMPT\nbash run_test.sh > testlog.out 2>&1\n"
    )
    raw = {"timed_out": False}
    phase("starting")
    started = docker("run", "-d", "-t", "-i", "--name", name, "--cpus", str(cfg.cpus), "--memory", cfg.memory,
                     "-e", "TERM=xterm-mono", "-w", "/testbed", "--add-host", "host.docker.internal:host-gateway",
                     image_of(i), "/bin/bash")
    if started.returncode:
        raise RuntimeError(f"docker run failed: {started.stderr.strip()[-500:]}")
    try:
        phase("applying")
        files = {"test": i["test_patch"], "pred": job.patch}
        docker("exec", name, "mkdir", "-p", "/tmp/spe")
        for key, text in files.items():
            docker("exec", "-i", name, "sh", "-c", f"cat > /tmp/spe/{key}.diff", input=text)
        for key in files:
            docker("exec", name, "bash", "-c", APPLY.format(name=key))
            out = docker("exec", name, "cat", f"/tmp/spe/{key}.out").stdout
            rc = docker("exec", name, "cat", f"/tmp/spe/{key}.rc").stdout
            raw[f"{key}_apply"], raw[f"{key}_apply_output"] = apply_state(rc, out), out[-3000:]
        phase("testing")
        t0 = time.time()
        try:
            docker("exec", name, "bash", "-i", "-c", script, timeout=cfg.timeout_minutes * 60)
        except subprocess.TimeoutExpired:
            raw["timed_out"] = True
        raw["test_seconds"] = round(time.time() - t0, 1)
        phase("collecting")
        got = docker("exec", name, "cat", "/testbed/testlog.out")
        if got.returncode:  # container gone (e.g. interrupted run): never cache this as a result
            raise RuntimeError(f"no test log: {got.stderr.strip()[-300:]}")
        log = got.stdout
    finally:
        docker("rm", "-f", name)
    raw["status"] = parse_pytest(log)
    raw["log"] = log
    return raw


def evaluate(job: Job, cfg, phase) -> dict:
    """Run (or take from the cache) and grade one job; writes the task folder. Returns the task record."""
    i = job.instance
    record = {"instance_id": i["instance_id"], "submission": job.submission, "image": image_of(i), "cached": False}
    if not job.patch.strip():
        return finish(job, cfg, record | {"outcome": "empty", "reason": "empty_patch", "resolved": False}, None)
    key = cache_key(job, cfg)
    cache_file = cfg.cache_dir / key[:2] / f"{key}.json.gz"
    t0 = time.time()
    if cache_file.exists():
        raw = json.loads(gzip.decompress(cache_file.read_bytes()))
        record["cached"] = True
    else:
        try:
            raw = run_container(job, cfg, phase)
        except Exception as e:  # one broken task must not stop the run
            return finish(job, cfg, record | {"outcome": "error", "reason": "error", "resolved": False,
                                              "error": str(e)[-1000:], "seconds": round(time.time() - t0, 1)}, None)
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_bytes(gzip.compress(json.dumps(raw).encode()))
    report = grade(raw["status"], i["FAIL_TO_PASS"], i["PASS_TO_PASS"])
    record |= {
        "outcome": "resolved" if report["resolved"] else "failed",
        "reason": reason(report, raw["status"], raw["pred_apply"], raw["test_apply"], raw["timed_out"]),
        "resolved": report["resolved"],
        "pred_apply": raw["pred_apply"],
        "test_apply": raw["test_apply"],
        "timed_out": raw["timed_out"],
        "tests_parsed": len(raw["status"]),
        "f2p": f"{len(report['FAIL_TO_PASS']['success'])}/{len(i['FAIL_TO_PASS'])}",
        "p2p_failed": len(report["PASS_TO_PASS"]["failure"]),
        "f2p_missing": len(report["f2p_missing"]),
        "test_seconds": raw.get("test_seconds"),
        "seconds": round(time.time() - t0, 1),
    }
    return finish(job, cfg, record, raw | {"report": report})


def finish(job: Job, cfg, record: dict, raw: dict | None) -> dict:
    d = job.task_dir
    d.mkdir(parents=True, exist_ok=True)
    (d / "patch.diff").write_text(job.patch)
    if raw:
        (d / "report.json.gz").write_bytes(gzip.compress(json.dumps(raw["report"], indent=1).encode()))
        (d / "status.json.gz").write_bytes(gzip.compress(json.dumps(raw["status"], indent=1).encode()))
        for key in ("pred", "test"):
            (d / f"{key}_apply.txt").write_text(f"state: {raw[f'{key}_apply']}\n\n{raw[f'{key}_apply_output']}")
        (d / "log_tail.txt").write_text("\n".join(raw["log"].splitlines()[-cfg.log_tail_lines:]))
        if cfg.keep_full_log:
            (d / "testlog.out.gz").write_bytes(gzip.compress(raw["log"].encode()))
    (d / "result.json").write_text(json.dumps(record, indent=1))
    return record
