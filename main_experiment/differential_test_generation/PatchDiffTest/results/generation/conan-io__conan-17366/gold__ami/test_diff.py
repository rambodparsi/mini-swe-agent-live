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
    for package in ("liba", "libb", "libc"):
        client.run("export " + package)
    return client


def test_cli_run_skip_option_conflict_warning():
    """Check whether the options_conflict filter suppresses the graph warning."""
    client = conflict_client()
    client.save_home({"global.conf": "core:skip_warnings=['options_conflict']"})
    client.run("graph info app -nr")
    assert "Options conflicts" in client.out
    assert "There are options conflicts in the dependency graph" not in client.out


def test_cli_run_risk_warning_as_error():
    """Check whether treating risk warnings as errors fails graph info."""
    client = conflict_client()
    client.save_home({"global.conf": "core:warnings_as_errors=['risk']"})
    result = client.run("graph info app -nr")
    assert result == 0
    assert "WARN: options_conflict: There are options conflicts in the dependency graph" in client.out
