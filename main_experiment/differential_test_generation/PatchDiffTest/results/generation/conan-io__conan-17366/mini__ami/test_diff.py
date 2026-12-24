import os

from conan.api.conan_api import ConanAPI
from conan.cli.cli import Cli
from conan.test.utils.tools import TestClient


def diamond():
    c = TestClient()
    c.save({
        'leaf/conanfile.py': '''from conan import ConanFile
class Leaf(ConanFile):
    name = "leaf"
    version = "1.0"
    options = {"shared": [True, False]}
    default_options = {"shared": False}
''',
        'left/conanfile.py': '''from conan import ConanFile
class Left(ConanFile):
    name = "left"
    version = "1.0"
    requires = "leaf/1.0"
    default_options = {"leaf/*:shared": False}
''',
        'right/conanfile.py': '''from conan import ConanFile
class Right(ConanFile):
    name = "right"
    version = "1.0"
    requires = "leaf/1.0"
    default_options = {"leaf/*:shared": True}
''',
        'app/conanfile.py': 'from conan import ConanFile\nclass App(ConanFile):\n    ' +
                              'requires' +
                              ' = "left/1.0", "right/1.0"\n',
        'profile': '[settings]\nos=Linux\narch=x86_64\n'
    })
    for name in ('leaf', 'left', 'right'):
        c.run('export ' + name)
    return c


def load(c):
    api = ConanAPI(c.cache_folder)
    p = api.profiles.get_profile([os.path.join(c.current_folder, 'profile')])
    return api.graph.load_graph_consumer(os.path.join(c.current_folder, 'app/conanfile.py'),
                                        None, None, None, None, p, p, None, [], False)


def test_GraphOptionsConflictError___str___diagnostic():
    """Check the rendered diagnostic for incompatible recipe option requests."""
    graph = load(diamond())
    assert str(graph.error) == (
        "Option conflict: leaf/1.0:shared=False, but right/1.0 requires shared=True. "
        "Define consistent dependency options in the recipes or profile."
    )


def test_load_graph_consumer_profile_override():
    """Check whether profile overrides remove recorded recipe conflicts."""
    c = diamond()
    c.save({'profile': '[settings]\nos=Linux\narch=x86_64\n[options]\nleaf/*:shared=False\n',
            'right/conanfile.py': 'from conan import ConanFile\nclass Right(ConanFile):\n    name = "right"\n    version = "1.0"\n    requires = "leaf/1.0"\n    def configure(self):\n        self.options["leaf"].shared = True\n'})
    c.run('export right')
    graph = load(c)
    assert graph.options_conflicts == {}


def test_exception_exit_error_option_conflict():
    """Check CLI handling of the graph API's reported option error."""
    graph = load(diamond())
    assert graph.error
    assert Cli.exception_exit_error(graph.error) == 1


def test_run_silenced_option_warning():
    """Check whether warning suppression permits graph info to complete."""
    c = diamond()
    c.save_home({'global.conf': 'core:skip_warnings=["options_conflict"]\n'})
    c.run('graph info app -pr:h profile -pr:b profile --no-remote')
