import os

from conan.api.conan_api import ConanAPI
from conan.test.utils.tools import TestClient


def diamond():
    c = TestClient()
    c.save({
        'common/conanfile.py': '''from conan import ConanFile
class Common(ConanFile):
    name = "common"
    version = "1.0"
    options = {"shared": [True, False]}
    default_options = {"shared": False}
''',
        'left/conanfile.py': '''from conan import ConanFile
class Left(ConanFile):
    name = "left"
    version = "1.0"
    requires = "common/1.0"
    default_options = {"common/*:shared": False}
''',
        'right/conanfile.py': '''from conan import ConanFile
class Right(ConanFile):
    name = "right"
    version = "1.0"
    requires = "common/1.0"
    default_options = {"common/*:shared": True}
''',
        'app/conanfile.py': '''from conan import ConanFile
class App(ConanFile):
    requires = "left/1.0", "right/1.0"
'''
    })
    for folder in ('common', 'left', 'right'):
        c.run('export ' + folder)
    return c


def graph_for(c):
    api = ConanAPI(c.cache_folder)
    host = api.profiles.get_profile(['default'])
    build = api.profiles.get_profile(['default'])
    return api.graph.load_graph_consumer(
        os.path.join(c.current_folder, 'app', 'conanfile.py'),
        None, None, None, None, host, build, None, [], False)


def test_load_graph_consumer_and_str_reports_option_conflict():
    """A conflicting diamond exposes the fatal option-specific graph error."""
    c = diamond()
    graph = graph_for(c)
    assert str(graph.error) == (
        "Option conflict: common/1.0:shared=False, but right/1.0 requires shared=True. "
        "Define consistent dependency options in the recipes or profile.")


def test_run_profile_override_suppresses_conflict_warning():
    """Profile overrides remove conflicts only in the rejecting implementation."""
    c = diamond()
    c.run('graph info app -o "common/*:shared=False"')
    assert 'There are options conflicts in the dependency graph' not in c.out, str(c.out)


def test_exception_exit_error_renders_reversed_diamond():
    """Reversing traversal renders the selected True and requested False values."""
    c = diamond()
    c.save({'app/conanfile.py': '''from conan import ConanFile
class App(ConanFile):
    requires = "right/1.0", "left/1.0"
'''})
    c.run('graph info app', assert_error=True)
    assert ('ERROR: Option conflict: common/1.0:shared=True, but left/1.0 requires shared=False. '
            'Define consistent dependency options in the recipes or profile.') in c.out
