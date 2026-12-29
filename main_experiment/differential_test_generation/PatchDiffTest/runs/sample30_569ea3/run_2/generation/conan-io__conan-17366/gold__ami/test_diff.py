from conan.test.utils.tools import TestClient, GenConanfile


MESSAGE = "There are options conflicts in the dependency graph"


def conflict_client():
    client = TestClient(light=True)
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


def test_Cli_run_conflict_warning_tag():
    """The default conflict warning displays the options_conflict tag only in Patch 1."""
    client = conflict_client()
    client.run("graph info app")
    assert "WARN: options_conflict: " + MESSAGE in client.out


def test_Cli_run_skip_risk_warning():
    """Skipping risk warnings suppresses the conflict warning only in Patch 2."""
    client = conflict_client()
    client.save_home({"global.conf": "core:skip_warnings=['risk']"})
    client.run("graph info app")
    assert "Options conflicts" in client.out
    assert MESSAGE not in client.out


def test_Cli_run_selective_warning_error():
    """Treating options_conflict as an error leaves graph info successful only in Patch 2."""
    client = conflict_client()
    client.save_home({"global.conf": "core:warnings_as_errors=['options_conflict']"})
    result = client.run("graph info app")
    assert result == 0
