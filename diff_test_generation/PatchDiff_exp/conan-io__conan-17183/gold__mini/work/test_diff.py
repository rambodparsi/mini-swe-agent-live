"""Behavioral distinctions for Bazel.build; all expectations describe Patch 1.

Patch 1 snapshots startup options and generated-rc existence in __init__,
whereas Patch 2 reads them on every build. Patch 1 also uses those startup
options for Windows shutdowns reached through build's command runner.
No Bazel executable is needed: the recipe records commands instead.
"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from conan.tools.google import Bazel, BazelToolchain


class Config:
    def __init__(self, paths):
        self.values = {"tools.google.bazel:bazelrc_path": paths}

    def get(self, name, default=None, check_type=None):
        return self.values.get(name, default)


def recipe(folder, paths):
    return SimpleNamespace(generators_folder=str(folder), conf=Config(paths), run=Mock())


def commands(cf):
    return [call.args[0] for call in cf.run.call_args_list]


@pytest.mark.parametrize("clean", [False, True])
@pytest.mark.parametrize("generated", [False, True])
def test_windows_shutdown_uses_same_startup_options(tmp_path, monkeypatch, clean, generated):
    """Patch 2 emits bare shutdowns, even though build selects explicit rc files."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    rc = tmp_path / BazelToolchain.bazelrc_name
    if generated:
        rc.write_text("")
    cf = recipe(tmp_path, [r"C:\settings\user.rc", "/extra.rc"])
    bazel = Bazel(cf)
    bazel.build(target="//app:bin", clean=clean)

    prefix = "bazel"
    if generated:
        prefix += " --bazelrc=" + str(rc).replace("\\", "/")
    prefix += " --bazelrc=C:/settings/user.rc --bazelrc=/extra.rc"
    build = prefix + " build"
    if generated:
        build += " --config=" + BazelToolchain.bazelrc_config
    build += " //app:bin"
    expected = [prefix + " clean", prefix + " shutdown"] if clean else []
    expected += [build, prefix + " shutdown"]
    assert commands(cf) == expected


@pytest.mark.parametrize("clean", [False, True])
def test_rc_paths_are_snapshotted_at_construction(tmp_path, monkeypatch, clean):
    """Patch 2 instead uses /new.rc after the configuration is changed."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf = recipe(tmp_path, ["/old.rc"])
    bazel = Bazel(cf)
    cf.conf.values["tools.google.bazel:bazelrc_path"] = ["/new.rc"]
    bazel.build(clean=clean)
    expected = ["bazel --bazelrc=/old.rc clean"] if clean else []
    expected += ["bazel --bazelrc=/old.rc build //..."]
    assert commands(cf) == expected


@pytest.mark.parametrize("initially_present", [False, True])
def test_generated_rc_existence_is_snapshotted(tmp_path, monkeypatch, initially_present):
    """Patch 2 notices file creation/removal; Patch 1 keeps its initial selection."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    rc = tmp_path / BazelToolchain.bazelrc_name
    if initially_present:
        rc.write_text("")
    cf = recipe(tmp_path, [])
    bazel = Bazel(cf)
    if initially_present:
        rc.unlink()
    else:
        rc.write_text("")
    bazel.build(clean=False)
    if initially_present:
        expected = ("bazel --bazelrc=" + str(rc).replace("\\", "/")
                    + " build --config=" + BazelToolchain.bazelrc_config + " //...")
    else:
        expected = "bazel build //..."
    assert commands(cf) == [expected]


def test_failed_windows_build_still_shuts_down_with_rc(tmp_path, monkeypatch):
    """The finally block must retain startup options even when build fails."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    cf = recipe(tmp_path, ["/server.rc"])
    cf.run.side_effect = [RuntimeError("build failed"), None]
    bazel = Bazel(cf)
    with pytest.raises(RuntimeError, match="build failed"):
        bazel.build(clean=False)
    assert commands(cf) == ["bazel --bazelrc=/server.rc build //...",
                            "bazel --bazelrc=/server.rc shutdown"]
