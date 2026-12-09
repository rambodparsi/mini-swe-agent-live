"""Observable Bazel.build differences; all expectations select Patch 1.

Patch 1 snapshots startup rc options and generated-config availability in
__init__, and reuses startup options for Windows shutdown. Patch 2 computes
options in each build and shuts down without them. No Bazel executable is used.
"""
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


@pytest.mark.parametrize("clean", [False, True])
@pytest.mark.parametrize("generated", [False, True])
def test_build_windows_shutdown_reuses_startup_options(tmp_path, monkeypatch,
                                                       clean, generated):
    """build -> _safe_run_command -> shutdown must preserve the rc selection.

    Patch 2 records plain 'bazel shutdown' instead of the expected rc options.
    """
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Windows")
    rc = tmp_path / BazelToolchain.bazelrc_name
    if generated:
        rc.write_text("", encoding="utf-8")
    cf = recipe(tmp_path, {RC_KEY: [r"C:\settings\custom.rc", "/other.rc"]})
    helper = Bazel(cf)
    helper.build(target="//pkg:lib", clean=clean)

    prefix = "bazel"
    if generated:
        prefix += " --bazelrc=" + rc.as_posix()
    prefix += " --bazelrc=C:/settings/custom.rc --bazelrc=/other.rc"
    build = prefix + " build"
    if generated:
        build += " --config=" + BazelToolchain.bazelrc_config
    build += " //pkg:lib"
    expected = [prefix + " clean", prefix + " shutdown"] if clean else []
    expected += [build, prefix + " shutdown"]
    assert [call.args[0] for call in cf.run.call_args_list] == expected


@pytest.mark.parametrize("clean", [False, True])
def test_build_keeps_initial_user_rc_paths(tmp_path, monkeypatch, clean):
    """Patch 1 keeps the initial paths; Patch 2 uses the replacement paths."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    values = {RC_KEY: ["/initial.rc"]}
    cf = recipe(tmp_path, values)
    helper = Bazel(cf)
    values[RC_KEY] = ["/replacement.rc"]
    helper.build(clean=clean)
    expected = ["bazel --bazelrc=/initial.rc clean"] if clean else []
    expected += ["bazel --bazelrc=/initial.rc build //..."]
    assert [call.args[0] for call in cf.run.call_args_list] == expected


@pytest.mark.parametrize("initially_exists", [False, True])
@pytest.mark.parametrize("clean", [False, True])
def test_build_snapshots_generated_rc_existence(tmp_path, monkeypatch,
                                                initially_exists, clean):
    """Changing rc existence after construction affects only Patch 2's build.

    Both the startup flag and the generated build config expose this difference.
    """
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    rc = tmp_path / BazelToolchain.bazelrc_name
    if initially_exists:
        rc.write_text("", encoding="utf-8")
    cf = recipe(tmp_path)
    helper = Bazel(cf)
    if initially_exists:
        rc.unlink()
    else:
        rc.write_text("", encoding="utf-8")
    helper.build(clean=clean)

    prefix = "bazel"
    if initially_exists:
        prefix += " --bazelrc=" + rc.as_posix()
    command = prefix + " build"
    if initially_exists:
        command += " --config=" + BazelToolchain.bazelrc_config
    command += " //..."
    expected = [prefix + " clean"] if clean else []
    expected += [command]
    assert [call.args[0] for call in cf.run.call_args_list] == expected


def test_repeated_build_retains_startup_options(tmp_path, monkeypatch):
    """Mutating a configured list between builds is visible only in Patch 2."""
    monkeypatch.setattr("conan.tools.google.bazel.platform.system", lambda: "Linux")
    paths = ["/first.rc"]
    cf = recipe(tmp_path, {RC_KEY: paths})
    helper = Bazel(cf)
    helper.build(target="//pkg:first", clean=False)
    paths.append("/second.rc")
    helper.build(target="//pkg:second", clean=False)
    assert [call.args[0] for call in cf.run.call_args_list] == [
        "bazel --bazelrc=/first.rc build //pkg:first",
        "bazel --bazelrc=/first.rc build //pkg:second",
    ]
