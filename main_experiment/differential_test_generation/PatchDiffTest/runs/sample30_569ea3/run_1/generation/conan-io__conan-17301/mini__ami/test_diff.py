from conan.test.utils.tools import TestClient


def test_Cli_run_max_cpu_count_description():
    """Check the changed max_cpu_count help text exposed by Cli.run."""
    client = TestClient()
    client.run("config list")
    assert (
        "tools.microsoft.msbuild:max_cpu_count: Argument for the /m when running "
        "MSBuild to build parallel projects. Use 0 to use all available CPUs"
    ) in str(client.out).splitlines()
