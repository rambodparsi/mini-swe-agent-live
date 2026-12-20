"""Log parsing and grading, copied from SWE-bench-Live evaluation/evaluation.py at afac77f (pytest parser only, the
parser of every SWE-bench-Live lite task), plus an outcome reason."""

STATUSES = ("FAILED", "PASSED", "SKIPPED", "ERROR", "XFAIL")


def parse_pytest(log: str) -> dict[str, str]:
    raw = {}
    for line in log.split("\n"):
        if line.startswith(STATUSES):
            if line.startswith("FAILED"):
                line = line.replace(" - ", " ")
            parts = line.split()
            if len(parts) > 1:
                raw[parts[1]] = parts[0]
    status = {}
    for test, s in raw.items():
        if s.upper() == "XFAIL" or "pass" in s.lower():
            status[test] = "pass"
        elif "skip" in s.lower():
            status[test] = "skip"
        else:
            status[test] = "fail"
    return status


def grade(status: dict[str, str], f2p: list[str], p2p: list[str]) -> dict:
    passed = {t for t, s in status.items() if "pass" in s}
    failed = {t for t, s in status.items() if "fail" in s}
    report = {
        "PASS_TO_PASS": {"success": sorted(passed & set(p2p)), "failure": sorted(failed & set(p2p))},
        "FAIL_TO_PASS": {"success": sorted(passed & set(f2p)), "failure": sorted(failed & set(f2p))},
    }
    f2p_ok = set(f2p) <= set(report["FAIL_TO_PASS"]["success"]) or len(report["FAIL_TO_PASS"]["success"]) == len(f2p)
    report["resolved"] = not report["PASS_TO_PASS"]["failure"] and not report["FAIL_TO_PASS"]["failure"] and f2p_ok
    report["f2p_missing"] = sorted(set(f2p) - set(status))
    report["p2p_missing"] = sorted(set(p2p) - set(status))
    return report


def reason(report: dict, status: dict, pred_apply: str, test_apply: str, timed_out: bool = False) -> str:
    """Why a task ended as it did. pred_apply/test_apply: ok, rejected_hunks, corrupt or failed."""
    if report["resolved"]:
        return "resolved"
    if timed_out:
        return "timeout"
    if pred_apply == "corrupt":
        return "patch_corrupt"
    if pred_apply != "ok":
        return "patch_rejected_hunks"
    if test_apply != "ok":
        return "test_patch_rejected_hunks"
    if not status:
        return "no_tests_ran"
    if report["FAIL_TO_PASS"]["failure"] or report["f2p_missing"]:
        return "f2p_fail"
    return "p2p_fail"
