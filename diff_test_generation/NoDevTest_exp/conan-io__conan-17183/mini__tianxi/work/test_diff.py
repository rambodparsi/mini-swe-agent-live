from types import SimpleNamespace

import pytest

from conan.tools.google import Bazel, BazelToolchain


class Config:
    def __init__(self, paths=()):
        self.values = {"tools.google.bazel:bazelrc_path": list(paths)}

    def get(self, key, default=None, check_type=None):
        return self.values.get(key, default)


def recipe(tmp_path, paths=()):
    calls = []
    return SimpleNamespace(generators_folder=str(tmp_path), conf=Config(paths), run=calls.append), calls


def startup(tmp_path, generated, paths):
    rcpaths = ([str(tmp_path / BazelToolchain.bazelrc_name)] if generated else []) + list(paths)
    return "bazel" + "".join(" --bazelrc=" + path.replace("\\", "/") for path in rcpaths)


@pytest.mark.parametrize("generated,paths", [
    (False, ["user.rc"]),
    (False, [r"C:\configs\first.rc", "second.rc"]),
    (True, []),
    (True, ["user.rc"]),
])
def test_test_command_uses_startup_options(tmp_path, monkeypatch, generated, paths):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    if generated:
        (tmp_path / BazelToolchain.bazelrc_name).touch()
    cf, calls = recipe(tmp_path, paths)
    Bazel(cf).test("//unit:all")
    assert calls == [startup(tmp_path, generated, paths) + " test //unit:all"]


@pytest.mark.parametrize("operation", ["build", "test", "direct"])
@pytest.mark.parametrize("generated", [False, True])
def test_windows_shutdown_uses_same_startup_options(tmp_path, monkeypatch, operation, generated):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    if generated:
        (tmp_path / BazelToolchain.bazelrc_name).touch()
    cf, calls = recipe(tmp_path, ["user.rc"])
    bazel = Bazel(cf)
    prefix = startup(tmp_path, generated, ["user.rc"])
    if operation == "build":
        bazel.build()
        config = " --config=" + BazelToolchain.bazelrc_config if generated else ""
        assert calls == [prefix + " clean", prefix + " shutdown",
                         prefix + " build" + config + " //...", prefix + " shutdown"]
    elif operation == "test":
        bazel.test("//unit:all")
        assert calls == [prefix + " test //unit:all", prefix + " shutdown"]
    else:
        bazel._safe_run_command("bazel info")
        assert calls == ["bazel info", prefix + " shutdown"]


def test_windows_shutdown_after_failure_keeps_startup_options(tmp_path, monkeypatch):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    cf, calls = recipe(tmp_path, ["user.rc"])

    def run(command):
        calls.append(command)
        if command.endswith(" build //..."):
            raise RuntimeError("build failed")

    cf.run = run
    bazel = Bazel(cf)
    with pytest.raises(RuntimeError, match="build failed"):
        bazel.build(clean=False)
    assert calls == ["bazel --bazelrc=user.rc build //...", "bazel --bazelrc=user.rc shutdown"]


@pytest.mark.parametrize("clean", [False, True])
def test_user_paths_are_captured_at_construction(tmp_path, monkeypatch, clean):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf, calls = recipe(tmp_path, ["original.rc"])
    bazel = Bazel(cf)
    cf.conf.values["tools.google.bazel:bazelrc_path"][:] = ["replacement.rc"]
    bazel.build(clean=clean)
    expected = ["bazel --bazelrc=original.rc clean"] if clean else []
    assert calls == expected + ["bazel --bazelrc=original.rc build //..."]


@pytest.mark.parametrize("initially_exists", [False, True])
@pytest.mark.parametrize("clean", [False, True])
def test_generated_rc_presence_is_captured_at_construction(tmp_path, monkeypatch, initially_exists, clean):
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    path = tmp_path / BazelToolchain.bazelrc_name
    if initially_exists:
        path.touch()
    cf, calls = recipe(tmp_path)
    bazel = Bazel(cf)
    if initially_exists:
        path.unlink()
    else:
        path.touch()
    bazel.build(clean=clean)
    prefix = startup(tmp_path, initially_exists, [])
    config = " --config=" + BazelToolchain.bazelrc_config if initially_exists else ""
    expected = [prefix + " clean"] if clean else []
    assert calls == expected + [prefix + " build" + config + " //..."]
