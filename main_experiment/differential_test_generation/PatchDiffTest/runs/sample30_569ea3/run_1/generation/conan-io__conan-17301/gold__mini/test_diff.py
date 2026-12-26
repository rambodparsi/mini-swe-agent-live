import textwrap

from conan.internal.default_settings import default_settings_yml
from conan.test.utils.mocks import ConanFileMock
from conan.test.utils.tools import TestClient
from conan.tools.cmake import CMake
from conan.tools.cmake.presets import write_cmake_presets
from conan.tools.microsoft import MSBuild
from conans.model.conf import ConfDefinition
from conans.model.settings import Settings


def recipe_with_negative_cpu_count():
    conf = ConfDefinition()
    conf.loads('tools.microsoft.msbuild:max_cpu_count=-3')
    recipe = ConanFileMock()
    recipe.conf = conf.get_conanfile_conf(None)
    settings = Settings.loads(default_settings_yml)
    settings.os = 'Windows'
    settings.arch = 'x86_64'
    settings.build_type = 'Release'
    settings.compiler = 'msvc'
    settings.compiler.version = '193'
    settings.compiler.runtime = 'dynamic'
    recipe.settings = settings
    return recipe


def test_CMake_test_cmake_cmd_line_args_negative_cpu_count(tmp_path):
    """Check negative CPU count forwarding to the Visual Studio RUN_TESTS command."""
    recipe = recipe_with_negative_cpu_count()
    recipe.folders.generators = '.'
    recipe.folders.set_base_generators(str(tmp_path))
    write_cmake_presets(recipe, 'toolchain', 'Visual Studio 17 2022', {})
    CMake(recipe).test()
    assert recipe.command == 'cmake --build "." --config Release --target RUN_TESTS -- /m:-3'


def test_MSBuild_command_negative_cpu_count():
    """Check whether command() preserves a negative CPU count in the /m switch."""
    command = MSBuild(recipe_with_negative_cpu_count()).command('project.sln')
    assert command == 'msbuild "project.sln" /p:Configuration="Release" /p:Platform=x64 /m:-3'


def test_Cli_run_negative_cpu_count_from_profile():
    """Check negative CPU count propagation from a CLI profile to MSBuild.command()."""
    client = TestClient()
    client.save({'conanfile.py': textwrap.dedent('''\
        from conan import ConanFile
        from conan.tools.microsoft import MSBuild

        class Pkg(ConanFile):
            settings = "os", "arch", "compiler", "build_type"
            def build(self):
                self.output.info("BUILD_COMMAND=" + MSBuild(self).command("Project.sln"))
        '''), 'myprofile': textwrap.dedent('''\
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
    client.run('create . --name=pkg --version=0.1 -pr=myprofile')
    line = next(line for line in str(client.out).splitlines() if 'BUILD_COMMAND=' in line)
    assert line == ('pkg/0.1: BUILD_COMMAND=msbuild "Project.sln" '
                    '/p:Configuration="Release" /p:Platform=x64 /m:-3')
