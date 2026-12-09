"""Exercise Bazel.build's Windows shutdown behavior without invoking Bazel.

Patch 1 propagates startup options through _safe_run_command, including its
finally block. Patch 2 supplies them to clean/build only, so its shutdowns
omit the rc files. All expectations below describe Patch 1's behavior.
"""
import importlib
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from conan.tools.google import Bazel, BazelToolchain


@pytest.mark.parametrize("clean", [False, True])
@pytest.mark.parametrize("rc_source", ["user", "generated", "both"])
def test_build_shutdown_uses_same_startup_options(tmp_path, monkeypatch, clean, rc_source):
    module = importlib.import_module("conan.tools.google.bazel")
    monkeypatch.setattr(module.platform, "system", lambda: "Windows")
    paths = []
    configs = []
    if rc_source in ("generated", "both"):
        generated = tmp_path / BazelToolchain.bazelrc_name
        generated.write_text("# generated rc\n", encoding="utf-8")
        paths.append(str(generated).replace("\\", "/"))
        configs.append(BazelToolchain.bazelrc_config)
    user_paths = [r"C:\custom\first.rc", "C:/custom/second.rc"] if rc_source in ("user", "both") else []
    paths.extend(path.replace("\\", "/") for path in user_paths)
    configs.append("release")
    values = {"tools.google.bazel:bazelrc_path": user_paths,
              "tools.google.bazel:configs": ["release"]}
    conf = SimpleNamespace(get=lambda key, default=None, check_type=None: values.get(key, default))
    recipe = SimpleNamespace(generators_folder=str(tmp_path), conf=conf, run=Mock())

    Bazel(recipe).build(target="//app:binary", args=["--keep_going"], clean=clean)

    prefix = "bazel" + "".join(" --bazelrc=" + path for path in paths)
    build = prefix + " build" + "".join(" --config=" + config for config in configs)
    expected = [prefix + " clean", prefix + " shutdown"] if clean else []
    expected += [build + " --keep_going //app:binary", prefix + " shutdown"]
    assert [call.args[0] for call in recipe.run.call_args_list] == expected


@pytest.mark.parametrize("clean", [False, True])
def test_build_failure_shutdown_keeps_startup_options(tmp_path, monkeypatch, clean):
    """The failing clean or build must still shut down with its rc options."""
    module = importlib.import_module("conan.tools.google.bazel")
    monkeypatch.setattr(module.platform, "system", lambda: "Windows")
    values = {"tools.google.bazel:bazelrc_path": ["C:/custom/build.rc"]}
    conf = SimpleNamespace(get=lambda key, default=None, check_type=None: values.get(key, default))
    failure = RuntimeError("command failed")
    recipe = SimpleNamespace(generators_folder=str(tmp_path), conf=conf,
                             run=Mock(side_effect=[failure, None]))
    bazel = Bazel(recipe)

    with pytest.raises(RuntimeError) as caught:
        bazel.build(target="//app:binary", clean=clean)

    assert caught.value is failure
    prefix = "bazel --bazelrc=C:/custom/build.rc"
    command = prefix + (" clean" if clean else " build //app:binary")
    assert [call.args[0] for call in recipe.run.call_args_list] == [
        command, prefix + " shutdown"
    ]
