"""Command-level regression tests for Bazel.build; no Bazel installation required."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from conan.tools.google import Bazel, BazelToolchain


RC_KEY = "tools.google.bazel:bazelrc_path"


def recipe(folder, values=None):
    values = {} if values is None else values
    conf = SimpleNamespace(get=lambda key, default=None, check_type=None:
                           values.get(key, default))
    return SimpleNamespace(generators_folder=str(folder), conf=conf, run=Mock())


def commands(cf):
    return [call.args[0] for call in cf.run.call_args_list]


@pytest.mark.parametrize("clean", [False, True])
def test_build_reads_updated_user_rc_paths(tmp_path, monkeypatch, clean):
    """Patch 1 reads the replacement paths; Patch 2 retains the original paths."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    values = {RC_KEY: ["/old.rc"]}
    cf = recipe(tmp_path, values)
    bazel = Bazel(cf)
    values[RC_KEY] = [r"C:\config\new.rc", "/override.rc"]
    bazel.build(target="//app:bin", clean=clean)
    prefix = "bazel --bazelrc=C:/config/new.rc --bazelrc=/override.rc"
    expected = [prefix + " clean"] if clean else []
    assert commands(cf) == expected + [prefix + " build //app:bin"]


@pytest.mark.parametrize("clean", [False, True])
def test_build_detects_generated_rc_created_after_construction(tmp_path, monkeypatch, clean):
    """Patch 1 enables the newly generated rc/config; Patch 2 misses both."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    cf = recipe(tmp_path)
    bazel = Bazel(cf)
    rc = tmp_path / BazelToolchain.bazelrc_name
    rc.write_text("# generated after helper construction\n")
    bazel.build(clean=clean)
    prefix = "bazel --bazelrc=" + rc.as_posix()
    expected = [prefix + " clean"] if clean else []
    assert commands(cf) == expected + [
        prefix + " build --config=" + BazelToolchain.bazelrc_config + " //..."
    ]


@pytest.mark.parametrize("clean", [False, True])
def test_build_detects_generated_rc_removed_after_construction(tmp_path, monkeypatch, clean):
    """Patch 1 drops a removed rc/config; Patch 2 still emits the stale options."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    rc = tmp_path / BazelToolchain.bazelrc_name
    rc.write_text("# existing generated configuration\n")
    cf = recipe(tmp_path)
    bazel = Bazel(cf)
    rc.unlink()
    bazel.build(clean=clean)
    expected = ["bazel clean"] if clean else []
    assert commands(cf) == expected + ["bazel build //..."]


@pytest.mark.parametrize("clean", [False, True])
def test_build_windows_shutdown_uses_plain_command(tmp_path, monkeypatch, clean):
    """Patch 1 uses plain shutdown; Patch 2 adds cached startup options."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    cf = recipe(tmp_path, {RC_KEY: [r"C:\config\user.rc", "/override.rc"]})
    bazel = Bazel(cf)
    bazel.build(target="//app:bin", clean=clean)
    prefix = "bazel --bazelrc=C:/config/user.rc --bazelrc=/override.rc"
    expected = [prefix + " clean", "bazel shutdown"] if clean else []
    assert commands(cf) == expected + [prefix + " build //app:bin", "bazel shutdown"]
