import textwrap

from conan.internal.default_settings import default_settings_yml
from conan.tools.cmake import CMake
from conan.tools.cmake.presets import write_cmake_presets
from conan.tools.microsoft import MSBuild
from conan.test.utils.mocks import ConanFileMock
from conan.test.utils.tools import TestClient
from conans.model.conf import ConfDefinition
from conans.model.settings import Settings


def configured_conanfile():
    settings = Settings.loads(default_settings_yml)
    settings.os = "Windows"
    settings.arch = "x86_64"
    settings.build_type = "Release"
    settings.compiler = "msvc"
    settings.compiler.version = "193"
    settings.compiler.runtime = "dynamic"
    conf = ConfDefinition()
    conf.loads("tools.microsoft.msbuild:max_cpu_count=-2")
    conanfile = ConanFileMock()
    conanfile.settings = settings
    conanfile.conf = conf.get_conanfile_conf(None)
    return conanfile


def test_CMake_test_cmake_cmd_line_args_negative_count(tmp_path):
    """Negative CPU counts become bare /m only in Patch 1's CMake test command."""
    conanfile = configured_conanfile()
    conanfile.folders.generators = "."
    conanfile.folders.set_base_generators(str(tmp_path))
    write_cmake_presets(conanfile, "toolchain", "Visual Studio 16 2019", {})
    CMake(conanfile).test()
    assert conanfile.command.split()[-1] == "/m"


def test_MSBuild_command_negative_count():
    """Negative CPU counts become bare /m only in Patch 1's MSBuild command."""
    command = MSBuild(configured_conanfile()).command("Project.sln")
    assert command.split()[-1] == "/m"


def test_Cli_run_negative_count_profile():
    """A negative profile CPU count reaches MSBuild as bare /m only in Patch 1."""
    client = TestClient()
    client.save({
        "conanfile.py": textwrap.dedent('''\
            from conan import ConanFile
            from conan.tools.microsoft import MSBuild

            class Pkg(ConanFile):
                settings = "os", "arch", "compiler", "build_type"
                def build(self):
                    self.output.info("COMMAND=" + MSBuild(self).command("Project.sln"))
        '''),
        "myprofile": textwrap.dedent('''\
            [settings]
            os=Windows
            arch=x86_64
            compiler=msvc
            compiler.version=193
            compiler.runtime=dynamic
            build_type=Release
            [conf]
            tools.microsoft.msbuild:max_cpu_count=-2
        '''),
    })
    client.run("create . --name=pkg --version=0.1 -pr=myprofile")
    command_line = next(line for line in str(client.out).splitlines() if "COMMAND=" in line)
    assert command_line.split()[-1] == "/m"
