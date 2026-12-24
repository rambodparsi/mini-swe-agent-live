import json

from conan.test.utils.tools import TestClient


def test_Cli_run_msbuild_cpu_configuration_description():
    """Check the changed max_cpu_count description exposed by Cli.run."""
    client = TestClient()
    client.run("config list tools.microsoft.msbuild:max_cpu_count --format=json")
    description = json.loads(str(client.out))["tools.microsoft.msbuild:max_cpu_count"]
    assert description == (
        "Argument for the /m when running MSBuild to build parallel projects. "
        "Use 0 to use all available CPUs"
    )
