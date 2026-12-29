from conan.test.utils.tools import TestClient


def test_Cli_run_config_list_max_cpu_count_description():
    """Check the configuration description changed only by Patch 1 through Cli.run."""
    client = TestClient()
    client.run("config list")
    assert (
        "Argument for the /m when running MSBuild to build parallel projects. "
        "Use 0 to use all available CPUs"
    ) in client.out
