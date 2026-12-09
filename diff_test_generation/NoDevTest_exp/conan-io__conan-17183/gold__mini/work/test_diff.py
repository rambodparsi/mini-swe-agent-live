from types import SimpleNamespace

import pytest

from conan.tools.google import Bazel, BazelToolchain


class Configuration:
    def __init__(self, paths=()):
        self.values = {"tools.google.bazel:bazelrc_path": list(paths)}

    def get(self, name, default=None, check_type=None):
        return self.values.get(name, default)


@pytest.fixture
def recipe(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    return SimpleNamespace(generators_folder=str(tmp_path), conf=Configuration(),
                           commands=[], run=None)


def prepare(recipe, paths=()):
    recipe.conf = Configuration(paths)
    recipe.run = recipe.commands.append
    return Bazel(recipe)


def generated_rc(recipe):
    from pathlib import Path
    return Path(recipe.generators_folder) / BazelToolchain.bazelrc_name


@pytest.mark.parametrize("generated", [False, True])
@pytest.mark.parametrize("paths", [["custom.rc"], [r"C:\config\first.rc", "second.rc"]])
def test_test_command_uses_startup_options(recipe, generated, paths):
    rc = generated_rc(recipe)
    if generated:
        rc.write_text("")
    bazel = prepare(recipe, paths)
    expected_paths = ([str(rc)] if generated else []) + paths
    options = "".join(" --bazelrc=" + path.replace("\\", "/") for path in expected_paths)
    bazel.test("//unit:all")
    assert recipe.commands == ["bazel" + options + " test //unit:all"]


@pytest.mark.parametrize("operation", ["build", "test", "direct"])
@pytest.mark.parametrize("failure", [False, True])
def test_windows_shutdown_uses_same_startup_options(recipe, monkeypatch, operation, failure):
    bazel = prepare(recipe, ["custom.rc"])
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")

    def run(command):
        recipe.commands.append(command)
        if failure and len(recipe.commands) == 1:
            raise RuntimeError("command failed")

    recipe.run = run

    def invoke():
        if operation == "build":
            bazel.build(clean=False)
        elif operation == "test":
            bazel.test("//unit:all")
        else:
            bazel._safe_run_command("bazel info")

    if failure:
        with pytest.raises(RuntimeError, match="command failed"):
            invoke()
    else:
        invoke()
    assert len(recipe.commands) == 2
    assert recipe.commands[-1] == "bazel --bazelrc=custom.rc shutdown"


def test_build_keeps_initial_user_paths(recipe):
    bazel = prepare(recipe, ["initial.rc"])
    recipe.conf.values["tools.google.bazel:bazelrc_path"] = ["later.rc"]
    bazel.build()
    assert recipe.commands == ["bazel --bazelrc=initial.rc clean",
                               "bazel --bazelrc=initial.rc build //..."]


def test_build_keeps_initial_absence_of_generated_file(recipe):
    bazel = prepare(recipe)
    generated_rc(recipe).write_text("")
    bazel.build(clean=False)
    assert recipe.commands == ["bazel build //..."]


def test_build_keeps_initial_presence_of_generated_file(recipe):
    rc = generated_rc(recipe)
    rc.write_text("")
    bazel = prepare(recipe)
    rc.unlink()
    bazel.build(clean=False)
    assert recipe.commands == [
        "bazel --bazelrc=" + str(rc).replace("\\", "/") +
        " build --config=" + BazelToolchain.bazelrc_config + " //..."
    ]


def test_build_keeps_initial_generator_folder(recipe, tmp_path):
    rc = generated_rc(recipe)
    rc.write_text("")
    bazel = prepare(recipe)
    new_folder = tmp_path / "new"
    new_folder.mkdir()
    recipe.generators_folder = str(new_folder)
    bazel.build(clean=False)
    assert recipe.commands == [
        "bazel --bazelrc=" + str(rc).replace("\\", "/") +
        " build --config=" + BazelToolchain.bazelrc_config + " //..."
    ]
