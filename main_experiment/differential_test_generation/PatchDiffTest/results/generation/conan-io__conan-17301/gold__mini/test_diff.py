import textwrap

from conan.internal.default_settings import default_settings_yml
from conan.tools.cmake import CMake
from conan.tools.cmake.presets import write_cmake_presets
from conan.test.utils.mocks import ConanFileMock
from conan.test.utils.tools import TestClient
from conans.model.conf import Conf
from conans.model.settings import Settings


def test_CMake_test_cmake_cmd_line_args_negative_count(tmp_path):
    """Negative CPU counts are preserved in Visual Studio test-target commands only by Patch 2."""
    settings = Settings.loads(default_settings_yml)
    settings.os = "Windows"
    settings.arch = "x86"
    settings.build_type = "Release"
    settings.compiler = "msvc"
    settings.compiler.runtime = "dynamic"
    settings.compiler.version = "193"
    conanfile = ConanFileMock()
    conanfile.settings = settings
    conanfile.conf = Conf()
    conanfile.conf.define("tools.microsoft.msbuild:max_cpu_count", -3)
    conanfile.folders.generators = "."
    conanfile.folders.set_base_generators(str(tmp_path))
    write_cmake_presets(conanfile, "toolchain", "Visual Studio 16 2019", {})

    CMake(conanfile).test()

    assert conanfile.command.split(" -- ", 1)[1] == "/m:-3"


def test_Cli_run_MSBuild_command_negative_profile_count():
    """CLI recipe builds preserve negative profile CPU counts in MSBuild commands only in Patch 2."""
    client = TestClient()
    client.save({
        "conanfile.py": textwrap.dedent('''\
            from conan import ConanFile
            from conan.tools.microsoft import MSBuild

            class Pkg(ConanFile):
                settings = "os", "arch", "compiler", "build_type"
                def build(self):
                    self.output.info("GENERATED_COMMAND=" + MSBuild(self).command("Project.sln"))
            '''),
        "myprofile": textwrap.dedent('''\
            [settings]
            os=Windows
            arch=x86_64
            compiler=msvc
            compiler.version=191
            compiler.runtime=dynamic
            build_type=Release
            [conf]
            tools.build:verbosity=quiet
            tools.microsoft.msbuild:max_cpu_count=-7
            '''),
    })

    client.run("create . --name=pkg --version=0.1 -pr=myprofile")

    command_line = next(line.split("GENERATED_COMMAND=", 1)[1]
                        for line in str(client.out).splitlines()
                        if "GENERATED_COMMAND=" in line)
    assert command_line == ('msbuild "Project.sln" /p:Configuration="Release" '
                            '/p:Platform=x64 /verbosity:Quiet /m:-7')
