from types import SimpleNamespace

import pytest

from conan.tools.google.bazel import Bazel
from conan.tools.google import BazelToolchain


RC_KEY = "tools.google.bazel:bazelrc_path"


class Configuration:
    def __init__(self, values=None):
        self.values = values or {}

    def get(self, key, default=None, check_type=None):
        value = self.values.get(key, default)
        if value is not None and check_type is not None:
            assert isinstance(value, check_type)
        return value


def recipe(tmp_path, paths=None):
    commands = []
    return SimpleNamespace(
        generators_folder=str(tmp_path),
        conf=Configuration({RC_KEY: paths or []}),
        run=commands.append,
        commands=commands,
    )


def rc_option(path):
    return " --bazelrc=" + str(path).replace("\\", "/")


@pytest.mark.parametrize("paths", [["custom.rc"], [r"C:\config\first.rc", "second.rc"]])
def test_test_command_uses_user_startup_options(tmp_path, monkeypatch, paths):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf = recipe(tmp_path, paths)
    Bazel(cf).test("//suite:all")
    opts = "".join(rc_option(path) for path in paths)
    assert cf.commands == ["bazel" + opts + " test //suite:all"]


def test_test_command_uses_generated_rc_before_user_rc(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    generated = tmp_path / BazelToolchain.bazelrc_name
    generated.write_text("")
    cf = recipe(tmp_path, ["user.rc"])
    Bazel(cf).test("//suite")
    assert cf.commands == [
        "bazel" + rc_option(generated) + rc_option("user.rc") + " test //suite"
    ]


@pytest.mark.parametrize("fails", [False, True])
def test_windows_shutdown_keeps_startup_options_even_on_failure(tmp_path, monkeypatch, fails):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    cf = recipe(tmp_path, ["server.rc"])

    def run(command):
        cf.commands.append(command)
        if fails and command == "bazel info":
            raise RuntimeError("command failed")

    cf.run = run
    helper = Bazel(cf)
    if fails:
        with pytest.raises(RuntimeError, match="command failed"):
            helper._safe_run_command("bazel info")
    else:
        helper._safe_run_command("bazel info")
    assert cf.commands == ["bazel info", "bazel --bazelrc=server.rc shutdown"]


def test_windows_clean_and_build_shutdown_use_same_rc(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    cf = recipe(tmp_path, ["server.rc"])
    Bazel(cf).build()
    assert cf.commands == [
        "bazel --bazelrc=server.rc clean",
        "bazel --bazelrc=server.rc shutdown",
        "bazel --bazelrc=server.rc build //...",
        "bazel --bazelrc=server.rc shutdown",
    ]


def test_build_preserves_initial_user_rc_configuration(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf = recipe(tmp_path, ["initial.rc"])
    helper = Bazel(cf)
    cf.conf.values[RC_KEY] = ["replacement.rc"]
    helper.build()
    assert cf.commands == [
        "bazel --bazelrc=initial.rc clean",
        "bazel --bazelrc=initial.rc build //...",
    ]


def test_build_preserves_initial_paths_after_list_mutation(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    paths = ["initial.rc"]
    cf = recipe(tmp_path, paths)
    helper = Bazel(cf)
    paths.append("late.rc")
    helper.build(clean=False)
    assert cf.commands == ["bazel --bazelrc=initial.rc build //..."]


@pytest.mark.parametrize("initially_exists", [False, True])
def test_generated_rc_presence_is_captured_at_construction(tmp_path, monkeypatch, initially_exists):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    generated = tmp_path / BazelToolchain.bazelrc_name
    if initially_exists:
        generated.write_text("")
    cf = recipe(tmp_path)
    helper = Bazel(cf)
    if initially_exists:
        generated.unlink()
    else:
        generated.write_text("")
    helper.build(clean=False)
    opts = rc_option(generated) if initially_exists else ""
    config = " --config=" + BazelToolchain.bazelrc_config if initially_exists else ""
    assert cf.commands == ["bazel" + opts + " build" + config + " //..."]


def test_build_does_not_switch_to_new_generators_folder(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    generated = tmp_path / BazelToolchain.bazelrc_name
    generated.write_text("")
    cf = recipe(tmp_path)
    helper = Bazel(cf)
    other = tmp_path / "other"
    other.mkdir()
    (other / BazelToolchain.bazelrc_name).write_text("")
    cf.generators_folder = str(other)
    helper.build(clean=False)
    assert cf.commands == [
        "bazel" + rc_option(generated) + " build --config="
        + BazelToolchain.bazelrc_config + " //..."
    ]
