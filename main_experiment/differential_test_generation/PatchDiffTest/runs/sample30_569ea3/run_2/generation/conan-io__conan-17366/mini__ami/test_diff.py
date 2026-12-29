import os

from conan.api.conan_api import ConanAPI
from conan.cli.cli import Cli
from conan.test.utils.tools import TestClient


def diamond():
    c = TestClient()
    c.save({
        'dep/conanfile.py': '''from conan import ConanFile
class Dep(ConanFile):
    name = "dep"
    version = "1.0"
    options = {"mode": ["one", "two", "profile"]}
    default_options = {"mode": "one"}
''',
        'left/conanfile.py': '''from conan import ConanFile
class Left(ConanFile):
    name = "left"
    version = "1.0"
    requires = "dep/1.0"
    default_options = {"dep/*:mode": "one"}
''',
        'right/conanfile.py': '''from conan import ConanFile
class Right(ConanFile):
    name = "right"
    version = "1.0"
    requires = "dep/1.0"
    default_options = {"dep/*:mode": "two"}
''',
        'app/conanfile.py': '''from conan import ConanFile
class App(ConanFile):
    requires = "left/1.0", "right/1.0"
'''
    })
    for name in ('dep', 'left', 'right'):
        c.run('export ' + name)
    return c


def graph(c, options=None):
    api = ConanAPI(c.cache_folder)
    host = api.profiles.get_profile([api.profiles.get_default_host()], options=options)
    build = c.get_default_build_profile()
    return api.graph.load_graph_consumer(
        os.path.join(c.current_folder, 'app', 'conanfile.py'),
        None, None, None, None, host, build, None, [], False)


def test_GraphOptionsConflictError_str_identifies_both_option_values():
    """Patch 1 renders the selected and requested values in a graph error."""
    c = diamond()
    result = graph(c)
    assert str(result.error) == (
        "Option conflict: dep/1.0:mode=one, but right/1.0 requires mode=two. "
        "Define consistent dependency options in the recipes or profile."
    )


def test_load_graph_consumer_profile_override_removes_conflicts():
    """Patch 1 does not record recipe conflicts resolved by a profile override."""
    c = diamond()
    result = graph(c, ['dep/*:mode=profile'])
    assert result.options_conflicts == {}


def test_exception_exit_error_option_conflict_exit_status():
    """Patch 1 exposes an option error that the CLI handler maps to exit code 1."""
    c = diamond()
    result = graph(c)
    assert result.error is not False
    assert Cli.exception_exit_error(result.error) == 1


def test_run_graph_info_reports_tagged_options_warning():
    """Patch 2 reaches graph printing and emits the tagged options warning."""
    c = diamond()
    c.run('graph info app', assert_error=None)
    assert (
        "WARN: options_conflict: There are options conflicts in the dependency graph"
        in c.out
    )
