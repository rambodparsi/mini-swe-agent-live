"""Differentiate negative MSBuild CPU-count handling via public entry points."""
import shlex
import textwrap

from conan.tools.cmake import CMake
from conan.tools.cmake.presets import write_cmake_presets
from conan.tools.microsoft import MSBuild
from conan.test.utils.mocks import ConanFileMock, MockSettings
from conan.test.utils.tools import TestClient
from conans.model.conf import Conf
from conans.model.settings import Settings


def configured_conanfile():
    conanfile = ConanFileMock()
    conanfile.settings = MockSettings({
        "os": "Windows", "arch": "x86_64", "build_type": "Release",
        "compiler": "msvc", "compiler.version": "193",
        "compiler.runtime": "dynamic",
    })
    conanfile.conf = Conf()
    conanfile.conf.define("tools.microsoft.msbuild:max_cpu_count", -2)
    return conanfile


def test_cmake_cmd_line_args_via_CMake_test_negative_cpu_count(tmp_path):
    """Negative CPU counts become a bare /m only in Patch 1's CMake test command."""
    conanfile = configured_conanfile()
    settings = Settings.loads(textwrap.dedent("""\
        os: [Windows]
        arch: [x86_64]
        build_type: [Release]
        compiler:
            msvc:
                version: ["193"]
                runtime: [dynamic]
                runtime_type: [Release, Debug]
        """))
    settings.os = "Windows"
    settings.arch = "x86_64"
    settings.build_type = "Release"
    settings.compiler = "msvc"
    settings.compiler.runtime = "dynamic"
    settings.compiler.version = "193"
    conanfile.settings = settings
    conanfile.folders.generators = "."
    conanfile.folders.set_base_generators(str(tmp_path))
    write_cmake_presets(conanfile, "toolchain", "Visual Studio 17 2022", {})
    CMake(conanfile).test()
    assert "/m" in shlex.split(conanfile.command)


def test_MSBuild_command_negative_cpu_count():
    """A negative CPU count becomes a bare /m only in Patch 1's MSBuild command."""
    command = MSBuild(configured_conanfile()).command("project.sln", targets=["static"])
    assert "/m" in shlex.split(command)


def test_Cli_run_negative_cpu_count_profile():
    """CLI profile parsing forwards a negative CPU count, producing bare /m only in Patch 1."""
    client = TestClient()
    client.save({
        "conanfile.py": textwrap.dedent('''\
            from conan import ConanFile
            from conan.tools.microsoft import MSBuild

            class Pkg(ConanFile):
                settings = "os", "arch", "compiler", "build_type"

                def build(self):
                    self.output.info(MSBuild(self).command("Project.sln"))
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
            tools.microsoft.msbuild:max_cpu_count=-2
            '''),
    })
    client.run("create . --name=pkg --version=0.1 -pr=myprofile")
    assert "/m" in client.out.split()
