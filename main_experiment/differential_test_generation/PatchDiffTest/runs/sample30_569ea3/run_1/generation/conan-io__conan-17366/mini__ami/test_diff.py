import os

from conan.test.utils.tools import TestClient
from conan.api.conan_api import ConanAPI


def diamond(option_type='[True, False]', first='False', second='True'):
    c = TestClient()
    c.save({
        'common/conanfile.py': f'''from conan import ConanFile
class Common(ConanFile):
    name = "common"
    version = "1.0"
    options = {{"mode": {option_type}}}
    default_options = {{"mode": {first}}}
''',
        'left/conanfile.py': f'''from conan import ConanFile
class Left(ConanFile):
    name = "left"
    version = "1.0"
    requires = "common/1.0"
    default_options = {{"common/*:mode": {first}}}
''',
        'right/conanfile.py': f'''from conan import ConanFile
class Right(ConanFile):
    name = "right"
    version = "1.0"
    requires = "common/1.0"
    default_options = {{"common/*:mode": {second}}}
''',
        'app/conanfile.py': '''from conan import ConanFile
class App(ConanFile):
    requires = "left/1.0", "right/1.0"
''',
    })
    for name in ('common', 'left', 'right'):
        c.run('export ' + name)
    return c


def load_diamond(c, profile=None):
    api = ConanAPI(cache_folder=c.cache_folder)
    host = (api.profiles.get_profile([profile]) if profile
            else c.get_default_host_profile())
    return api.graph.load_graph_consumer(
        os.path.join(c.current_folder, 'app', 'conanfile.py'),
        None, None, None, None, host, c.get_default_build_profile(), None, [], False)


def test_GraphOptionsConflictError__str__boolean_diagnostic():
    """Patch 1 supplies a specific diagnostic instead of a successful graph."""
    graph = load_diamond(diamond())
    assert str(graph.error) == (
        'Option conflict: common/1.0:mode=False, but right/1.0 requires mode=True. '
        'Define consistent dependency options in the recipes or profile.')


def test_load_graph_consumer_profile_resolves_recipe_conflict():
    """Patch 1 applies profile precedence before collecting diamond conflicts."""
    c = diamond()
    c.save({'override': '[options]\ncommon/*:mode=False\n'})
    graph = load_diamond(c, os.path.join(c.current_folder, 'override'))
    assert graph.options_conflicts == {}


def test_exception_exit_error_enum_conflict_output():
    """Patch 1 reports enum conflicts through the CLI exception handler."""
    c = diamond("['small', 'large']", "'small'", "'large'")
    c.run('graph info app', assert_error=True)
    assert ('ERROR: Option conflict: common/1.0:mode=small, but right/1.0 '
            'requires mode=large.') in c.out


def test_Cli_run_conflicting_graph_warns_and_completes():
    """Patch 2 completes graph info and emits its new tagged warning."""
    c = diamond()
    c.run('graph info app --format=json')
    assert 'WARN: options_conflict: There are options conflicts in the dependency graph' in c.out
