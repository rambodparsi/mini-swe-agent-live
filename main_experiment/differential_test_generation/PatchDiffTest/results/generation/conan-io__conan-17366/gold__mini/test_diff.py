import os
import pytest
from conan.test.utils.tools import TestClient
from conan.api.conan_api import ConanAPI
from conan.cli.cli import Cli


@pytest.fixture
def diamond():
    client = TestClient()
    client.save({
        "dep/conanfile.py": '''from conan import ConanFile
class Dep(ConanFile):
    name = "dep"
    version = "1.0"
    options = {"shared": [True, False]}
    default_options = {"shared": False}
''',
        "left/conanfile.py": '''from conan import ConanFile
class Left(ConanFile):
    name = "left"
    version = "1.0"
    requires = "dep/1.0"
    default_options = {"dep/*:shared": False}
''',
        "right/conanfile.py": '''from conan import ConanFile
class Right(ConanFile):
    name = "right"
    version = "1.0"
    requires = "dep/1.0"
    default_options = {"dep/*:shared": True}
''',
        "conanfile.py": '''from conan import ConanFile
class Root(ConanFile):
    requires = "left/1.0", "right/1.0"
''',
        "empty_profile": "[settings]\n",
    })
    for name in ("dep", "left", "right"):
        client.run("export " + name)
    return client


def test_load_graph_consumer__str__exception_exit_error(diamond):
    """An unresolved diamond becomes a fatal, precisely formatted option error in Patch 2."""
    api = ConanAPI(diamond.cache_folder)
    profile = api.profiles.get_profile([os.path.join(diamond.current_folder, "empty_profile")])
    graph = api.graph.load_graph_consumer(
        os.path.join(diamond.current_folder, "conanfile.py"),
        None, None, None, None, profile, profile, None, [], False)

    assert str(graph.error) == (
        "Option conflict: dep/1.0:shared=False, but right/1.0 requires shared=True. "
        "Define consistent dependency options in the recipes or profile."
    )
    assert Cli(api).exception_exit_error(graph.error) == 1


def test_run_profile_resolved_conflict_warning(diamond):
    """Only Patch 1 warns about recipe conflicts already resolved by a profile."""
    diamond.run('graph info . -pr empty_profile -o "dep/*:shared=False"')
    assert "There are options conflicts in the dependency graph" in diamond.out
