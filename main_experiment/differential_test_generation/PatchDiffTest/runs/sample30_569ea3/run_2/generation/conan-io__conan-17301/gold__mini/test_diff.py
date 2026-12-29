import textwrap

from conan.tools.cmake import CMake
from conan.tools.cmake.presets import write_cmake_presets
from conan.tools.microsoft import MSBuild
from conan.test.utils.mocks import ConanFileMock, MockSettings
from conan.test.utils.tools import TestClient
from conans.model.conf import Conf
from conans.model.settings import Settings
from conan.internal.default_settings import default_settings_yml


def recipe_with_negative_cpu_count():
    recipe = ConanFileMock()
    recipe.settings = MockSettings({"build_type": "Release", "compiler": "msvc",
                                     "compiler.version": "193", "os": "Windows",
                                     "arch": "x86_64", "compiler.runtime": "dynamic"})
    recipe.conf = Conf()
    recipe.conf.define("tools.microsoft.msbuild:max_cpu_count", -2)
    return recipe


def test_cmake_test_cmake_cmd_line_args_negative_cpu_count(tmp_path):
    """Check negative CPU count forwarding through CMake.test's Visual Studio build."""
    recipe = recipe_with_negative_cpu_count()
    settings = Settings.loads(default_settings_yml)
    settings.os = "Windows"
    settings.arch = "x86_64"
    settings.build_type = "Release"
    settings.compiler = "msvc"
    settings.compiler.runtime = "dynamic"
    settings.compiler.version = "193"
    recipe.settings = settings
    recipe.folders.generators = "."
    recipe.folders.set_base_generators(str(tmp_path))
    write_cmake_presets(recipe, "toolchain", "Visual Studio 17 2022", {})
    CMake(recipe).test()
    assert recipe.command == (
        'cmake --build "." --config Release --target RUN_TESTS -- /m'
    )


def test_msbuild_command_negative_cpu_count():
    """Check how MSBuild.command serializes a directly configured negative count."""
    command = MSBuild(recipe_with_negative_cpu_count()).command("project.sln")
    assert command.split()[-1] == "/m"


def test_cli_run_negative_cpu_count_profile():
    """Check negative CPU count propagation from a CLI profile to MSBuild.command."""
    client = TestClient()
    client.save({"conanfile.py": textwrap.dedent('''\
        from conan import ConanFile
        from conan.tools.microsoft import MSBuild

        class Pkg(ConanFile):
            settings = "os", "arch", "compiler", "build_type"

            def build(self):
                self.output.info("MSBUILD_COMMAND=" + MSBuild(self).command("Project.sln"))
        '''), "myprofile": textwrap.dedent('''\
        [settings]
        os=Windows
        arch=x86_64
        compiler=msvc
        compiler.version=191
        compiler.runtime=dynamic
        build_type=Release
        [conf]
        tools.microsoft.msbuild:max_cpu_count=-3
        ''')})
    client.run("create . --name=pkg --version=0.1 -pr=myprofile")
    command_line = next(line for line in str(client.out).splitlines()
                        if "MSBUILD_COMMAND=" in line)
    assert command_line.split("MSBUILD_COMMAND=", 1)[1] == (
        'msbuild "Project.sln" /p:Configuration="Release" /p:Platform=x64 /m'
    )
