import textwrap

from conan.test.utils.mocks import ConanFileMock, MockSettings
from conan.test.utils.tools import TestClient
from conan.tools.cmake import CMake
from conan.tools.cmake.presets import write_cmake_presets
from conan.tools.microsoft import MSBuild
from conans.model.conf import Conf
from conans.model.settings import Settings
from conan.internal.default_settings import default_settings_yml


def cmake_recipe(tmp_path):
    settings = Settings.loads(default_settings_yml)
    settings.os = 'Windows'
    settings.arch = 'x86'
    settings.build_type = 'Release'
    settings.compiler = 'msvc'
    settings.compiler.runtime = 'dynamic'
    settings.compiler.version = '193'
    recipe = ConanFileMock()
    recipe.settings = settings
    recipe.conf = Conf()
    recipe.conf.define('tools.microsoft.msbuild:max_cpu_count', -2)
    recipe.folders.generators = '.'
    recipe.folders.set_base_generators(str(tmp_path))
    write_cmake_presets(recipe, 'toolchain', 'Visual Studio 14 2015', {})
    return recipe


def test_cmake_cmd_line_args_negative_count_via_build(tmp_path):
    """Check negative CPU-count spelling in the helper via public CMake.build."""
    recipe = cmake_recipe(tmp_path)
    CMake(recipe).build()
    assert '/m' in recipe.command.split()


def test_msbuild_command_negative_count():
    """Check whether MSBuild.command normalizes a negative CPU count to /m."""
    recipe = ConanFileMock()
    recipe.settings = MockSettings({'build_type': 'Release', 'compiler': 'gcc',
                                    'compiler.version': '7', 'os': 'Linux',
                                    'arch': 'x86_64'})
    recipe.conf = Conf()
    recipe.conf.define('tools.microsoft.msbuild:max_cpu_count', -2)
    command = MSBuild(recipe).command('project.sln')
    assert '/m' in command.split()


def test_cmake_test_negative_count(tmp_path):
    """Check negative CPU-count spelling on the Visual Studio test-target path."""
    recipe = cmake_recipe(tmp_path)
    CMake(recipe).test()
    assert '/m' in recipe.command.split()


def test_cli_run_negative_msbuild_count():
    """Check propagation of a negative profile CPU count through Cli.run."""
    client = TestClient()
    client.save({'conanfile.py': textwrap.dedent('''\
        from conan import ConanFile
        from conan.tools.microsoft import MSBuild

        class Pkg(ConanFile):
            settings = 'os', 'arch', 'compiler', 'build_type'
            def build(self):
                self.output.info('COMMAND: ' + MSBuild(self).command('Project.sln'))
        '''), 'myprofile': textwrap.dedent('''\
        [settings]
        os=Windows
        arch=x86_64
        compiler=msvc
        compiler.version=191
        compiler.runtime=dynamic
        build_type=Release
        [conf]
        tools.microsoft.msbuild:max_cpu_count=-2
        ''')})
    client.run('create . --name=pkg --version=0.1 -pr=myprofile')
    command_line = next(line for line in str(client.out).splitlines() if 'COMMAND:' in line)
    assert '/m' in command_line.split()
