from conan.test.utils.tools import TestClient, GenConanfile


def conflict_client():
    client = TestClient()
    client.save({
        "liba/conanfile.py": GenConanfile("liba", "0.1").with_option(
            "myoption", [1, 2, 3], default=1),
        "libb/conanfile.py": GenConanfile("libb", "0.1").with_requires("liba/0.1"),
        "libc/conanfile.py": GenConanfile("libc", "0.1").with_requirement(
            "liba/0.1", options={"myoption": 2}),
        "app/conanfile.py": GenConanfile().with_requires("libb/0.1", "libc/0.1"),
    })
    for name in ("liba", "libb", "libc"):
        client.run("export " + name)
    return client


def test_cli_run_conflict_warning_tag():
    """Cli.run displays the options_conflict tag rather than risk by default."""
    client = conflict_client()
    client.run("graph info app")
    assert "WARN: options_conflict: There are options conflicts in the dependency graph" in client.out


def test_cli_run_skip_options_conflict_warning():
    """Cli.run suppresses the conflict warning when options_conflict is skipped."""
    client = conflict_client()
    client.save_home({"global.conf": "core:skip_warnings=['options_conflict']"})
    client.run("graph info app")
    assert "Options conflicts" in client.out
    assert "There are options conflicts in the dependency graph" not in client.out


def test_cli_run_risk_warning_is_fatal():
    """Cli.run fails on the conflict when risk warnings are configured as errors."""
    client = conflict_client()
    client.save_home({"global.conf": "core:warnings_as_errors=['risk']"})
    client.run("graph info app", assert_error=True)
    assert "risk: There are options conflicts in the dependency graph" in client.out
