from types import SimpleNamespace

import pytest

from conan.tools.google import Bazel, BazelToolchain


RC_KEY = "tools.google.bazel:bazelrc_path"


class Config:
    def __init__(self, paths=()):
        self.values = {RC_KEY: list(paths)}

    def get(self, key, default=None, check_type=None):
        return self.values.get(key, default)


def recipe(tmp_path, paths=()):
    commands = []
    return SimpleNamespace(generators_folder=str(tmp_path),
                           conf=Config(paths), run=commands.append,
                           commands=commands)


@pytest.mark.parametrize("paths, options", [
    (["user.rc"], " --bazelrc=user.rc"),
    ([r"C:\config\first.rc", "second.rc"],
     " --bazelrc=C:/config/first.rc --bazelrc=second.rc"),
])
def test_test_command_uses_user_startup_options(tmp_path, monkeypatch, paths, options):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf = recipe(tmp_path, paths)
    Bazel(cf).test("//app:tests")
    assert cf.commands == ["bazel" + options + " test //app:tests"]


def test_test_command_uses_generated_rc_before_user_rc(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    rc = tmp_path / BazelToolchain.bazelrc_name
    rc.write_text("")
    cf = recipe(tmp_path, ["user.rc"])
    Bazel(cf).test("//...")
    assert cf.commands == [f"bazel --bazelrc={rc.as_posix()} --bazelrc=user.rc test //..."]


@pytest.mark.parametrize("operation", ["build", "test"])
def test_windows_shutdown_keeps_startup_options(tmp_path, monkeypatch, operation):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    cf = recipe(tmp_path, ["user.rc"])
    bazel = Bazel(cf)
    if operation == "build":
        bazel.build(clean=False)
    else:
        bazel.test("//...")
    assert cf.commands[-1] == "bazel --bazelrc=user.rc shutdown"


def test_windows_shutdown_keeps_options_after_command_failure(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    cf = recipe(tmp_path, ["user.rc"])

    def run(command):
        cf.commands.append(command)
        if not command.endswith(" shutdown"):
            raise RuntimeError("command failed")

    cf.run = run
    bazel = Bazel(cf)
    with pytest.raises(RuntimeError, match="command failed"):
        bazel.build(clean=False)
    assert cf.commands == ["bazel --bazelrc=user.rc build //...",
                           "bazel --bazelrc=user.rc shutdown"]


def test_rc_paths_are_snapshot_at_construction(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf = recipe(tmp_path, ["original.rc"])
    bazel = Bazel(cf)
    cf.conf.values[RC_KEY] = ["replacement.rc"]
    bazel.build()
    assert cf.commands == ["bazel --bazelrc=original.rc clean",
                           "bazel --bazelrc=original.rc build //..."]


def test_new_generated_rc_is_not_detected_after_construction(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf = recipe(tmp_path)
    bazel = Bazel(cf)
    (tmp_path / BazelToolchain.bazelrc_name).write_text("")
    bazel.build(clean=False)
    assert cf.commands == ["bazel build //..."]


def test_removed_generated_rc_remains_in_cached_command(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    rc = tmp_path / BazelToolchain.bazelrc_name
    rc.write_text("")
    cf = recipe(tmp_path)
    bazel = Bazel(cf)
    rc.unlink()
    bazel.build(clean=False)
    assert cf.commands == [f"bazel --bazelrc={rc.as_posix()} build"
                           f" --config={BazelToolchain.bazelrc_config} //..."]
