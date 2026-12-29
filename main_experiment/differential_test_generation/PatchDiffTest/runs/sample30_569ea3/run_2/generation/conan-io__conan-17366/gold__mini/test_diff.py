import os

from conan.api.conan_api import ConanAPI
from conan.test.utils.tools import TestClient


def make_diamond():
    client = TestClient()
    client.save({
        'dep/conanfile.py': '''from conan import ConanFile
class Dep(ConanFile):
    name = "dep"
    version = "1.0"
    options = {"shared": [True, False]}
    default_options = {"shared": False}
''',
        'left/conanfile.py': '''from conan import ConanFile
class Left(ConanFile):
    name = "left"
    version = "1.0"
    requires = "dep/1.0"
    default_options = {"dep/*:shared": False}
''',
        'right/conanfile.py': '''from conan import ConanFile
class Right(ConanFile):
    name = "right"
    version = "1.0"
    requires = "dep/1.0"
    default_options = {"dep/*:shared": True}
''',
        'app/conanfile.py': '''from conan import ConanFile
class App(ConanFile):
    requires = "left/1.0", "right/1.0"
''',
    })
    for recipe in ('dep', 'left', 'right'):
        client.run('export ' + recipe)
    return client


def test_GraphOptionsConflictError_str_Cli_run_exception_exit_error():
    """Distinguish the CLI conflict error and its string from a risk warning."""
    client = make_diamond()
    result = client.run('graph info app', assert_error=True)
    assert result == 1
    assert ("ERROR: Option conflict: dep/1.0:shared=False, "
            "but right/1.0 requires shared=True.") in client.out


def test_load_graph_consumer_profile_override():
    """Distinguish profile-aware conflict detection from raw recipe conflict recording."""
    client = make_diamond()
    api = ConanAPI(client.cache_folder)
    host = api.profiles.get_profile(['default'], options=['dep/*:shared=False'])
    build = api.profiles.get_profile(['default'])
    graph = api.graph.load_graph_consumer(
        os.path.join(client.current_folder, 'app', 'conanfile.py'),
        None, None, None, None, host, build, None, [], False)
    assert graph.options_conflicts == {}
