import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

from docutils.utils import new_document

import pytest

from sphinx.pycode import ModuleAnalyzer
from sphinx.ext.autodoc import Options
from sphinx.ext.autodoc.directive import DocumenterBridge
from sphinx.ext.autosummary import import_by_name
from sphinx.ext.autosummary.generate import generate_autosummary_docs, main
from sphinx.testing.util import SphinxTestApp


@pytest.fixture
def native(tmp_path, monkeypatch):
    name = 'diff_native_fixture'
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, name, raising=False)
    binary = tmp_path / (name + '.so')
    binary.write_bytes(b'')
    stub = tmp_path / (name + '.pyi')
    stub.write_text('"""STUB_MODULE_DOCUMENTATION"""\ndef helper(value: int) -> str:\n    """STUB_FUNCTION_DOCUMENTATION"""\n    ...\n', encoding='utf8')
    yield name, binary, stub
    sys.modules.pop(name, None)
    ModuleAnalyzer.cache.clear()


@pytest.fixture
def app(tmp_path):
    src = tmp_path / 'docs'
    src.mkdir()
    (src / 'conf.py').write_text("extensions = ['sphinx.ext.autodoc', 'sphinx.ext.autosummary']\n", encoding='utf8')
    (src / 'index.rst').write_text('Index\n=====\n', encoding='utf8')
    application = SphinxTestApp(srcdir=src, buildername='dummy')
    yield application
    application.cleanup()


def loaded_native(native, monkeypatch, source=None):
    name, binary, stub = native
    if source is not None:
        stub.write_text(source, encoding='utf8')
    module = ModuleType(name)
    module.__file__ = str(binary)
    monkeypatch.setitem(sys.modules, name, module)
    return module


def make_bridge(app):
    document = new_document('test')
    document.settings.tab_width = 8
    return DocumenterBridge(app.env, document.reporter, Options(), 0, SimpleNamespace(document=document))


def test_get_module_source_native_stub(native, monkeypatch):
    """Native modules use sibling source stubs only in Patch 1."""
    module = loaded_native(native, monkeypatch)
    filename, source = ModuleAnalyzer.get_module_source(module.__name__)
    assert Path(filename) == native[2]
    assert source is None


def test_for_module_native_attribute_docs(native, monkeypatch):
    """Attribute comments in a loaded native module's stub are analyzed only by Patch 1."""
    module = loaded_native(native, monkeypatch, '#: Attribute documentation\nanswer: int = 42\n')
    result = ModuleAnalyzer.for_module(module.__name__).find_attr_docs()
    assert result == {('', 'answer'): ['Attribute documentation', '']}


def test_generate_native_stub_documentation(native, app):
    """Autodoc generates module text from a native stub only in Patch 2."""
    bridge = make_bridge(app)
    documenter = app.registry.documenters['module'](bridge, native[0])
    documenter.generate()
    assert '   STUB_MODULE_DOCUMENTATION' in list(bridge.result)


def test_import_by_name_native_stub_function(native):
    """Autosummary resolves a stub-only function only in Patch 2."""
    name, obj, parent, modname = import_by_name(native[0] + '.helper')
    assert (name, obj.__doc__, modname) == (
        native[0] + '.helper', 'STUB_FUNCTION_DOCUMENTATION', native[0]
    )


def test_import_by_name_StubFileLoader_get_source_encoding(native):
    """Stub imports decode an encoding cookie through get_source in Patch 2."""
    native[2].write_bytes(b'# coding: latin-1\r\n"""caf\xe9"""\r\n')
    name, obj, parent, modname = import_by_name(native[0])
    assert obj.__doc__ == 'café'


def test_read_native_stub_doctree(native, app):
    """Builder.read includes a native stub's docstring only in Patch 2."""
    (app.srcdir / 'index.rst').write_text('Index\n=====\n\n.. automodule:: ' + native[0] + '\n', encoding='utf8')
    app.builder.read()
    assert 'STUB_MODULE_DOCUMENTATION' in app.env.get_doctree('index').astext()


def test_generate_autosummary_docs_native_function(native, app, tmp_path):
    """Autosummary writes a function page from a native stub only in Patch 2."""
    source = tmp_path / 'summary.rst'
    source.write_text('API\n===\n\n.. autosummary::\n   :toctree: generated\n\n   ' + native[0] + '.helper\n', encoding='utf8')
    output = tmp_path / 'generated'
    result = generate_autosummary_docs([str(source)], output_dir=str(output), app=app)
    page = output / (native[0] + '.helper.rst')
    assert page in result


def test_format_signature_native_overloads(native, monkeypatch, app):
    """Class signatures use native stub constructor overloads only in Patch 1."""
    module = loaded_native(native, monkeypatch, 'from typing import overload\nclass Widget:\n    @overload\n    def __init__(self, value: int) -> None: ...\n    @overload\n    def __init__(self, value: str, *, flag: bool = False) -> None: ...\n')
    exec('class Widget:\n    def __init__(self, value):\n        pass\n', module.__dict__)
    bridge = make_bridge(app)
    documenter = app.registry.documenters['class'](bridge, native[0] + '.Widget')
    documenter.fullname = native[0] + '.Widget'
    documenter.doc_as_attr = False
    documenter.parent = module
    documenter.object = module.Widget
    documenter.objpath = ['Widget']
    documenter.args = None
    documenter.retann = None
    assert documenter.format_signature() == (
        '(value: int)\n(value: str, *, flag: bool = False)'
    )


def test_main_native_stub_generation(native, tmp_path):
    """The autosummary CLI writes pages for native stub classes only in Patch 2."""
    native[2].write_text('class Widget:\n    """STUB_CLASS_DOCUMENTATION"""\n    def method(self): ...\n', encoding='utf8')
    source = tmp_path / 'api.rst'
    source.write_text('API\n===\n\n.. autosummary::\n   :toctree: generated\n\n   ' + native[0] + '.Widget\n', encoding='utf8')
    output = tmp_path / 'cli_output'
    main(['-o', str(output), str(source)])
    page = output / (native[0] + '.Widget.rst')
    assert '.. autoclass:: Widget' in page.read_text(encoding='utf8')
