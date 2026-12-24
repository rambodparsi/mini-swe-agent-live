"""Behavioral differences between native-stub importing and static stub analysis."""
import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import sys
from types import SimpleNamespace

from docutils.utils import new_document

import pytest

from sphinx.ext.autodoc.directive import DocumenterBridge
from sphinx.ext.autodoc import Options
from sphinx.ext.autosummary import import_by_name
from sphinx.pycode import ModuleAnalyzer
from sphinx.pycode.parser import Parser


class NativeModule(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """An external native-extension stand-in with a separately supplied stub."""

    def __init__(self, name, path):
        self.name = name
        self.path = path

    def find_spec(self, fullname, path=None, target=None):
        if fullname == self.name:
            return importlib.util.spec_from_file_location(fullname, self.path, loader=self)
        return None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        exec('value = "runtime"\ndef work(runtime):\n    """Runtime documentation."""\n', module.__dict__)

    def get_source(self, fullname):
        return None


@pytest.fixture
def native_module(tmp_path, monkeypatch):
    name = 'diff_native_fixture'
    path = tmp_path / (name + importlib.machinery.EXTENSION_SUFFIXES[0])
    path.touch()
    stub = tmp_path / (name + '.pyi')
    source = '# coding: latin-1\nvalue = "caf\xe9"\ndef work(stub):\n    """Stub documentation."""\n'
    stub.write_bytes(source.encode('latin-1'))
    finder = NativeModule(name, path)
    monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.setattr(sys, 'meta_path', [finder, *sys.meta_path])
    yield name, stub, source
    sys.modules.pop(name, None)


@pytest.fixture
def bridge(app):
    app.setup_extension('sphinx.ext.autodoc')
    document = new_document('test-input')
    document.settings.tab_width = 8
    return DocumenterBridge(app.env, document.reporter, Options(), 0, SimpleNamespace(document=document))


def signature_documenter(bridge, tmp_path, monkeypatch, kind):
    name = 'diff_signature_fixture'
    module = type(sys)(name)
    exec('def work(runtime): pass\nclass Widget:\n    def __init__(self, runtime=1): pass\n    def method(self, runtime): pass\n', module.__dict__)
    monkeypatch.setitem(sys.modules, name, module)
    stub = tmp_path / 'signatures.pyi'
    stub.write_text('def work(stub, /, *, flag=False) -> int: ...\nclass Widget:\n    def __init__(self, label, /, *, count=2) -> None: ...\n    def method(self, item, *, enabled=True) -> str: ...\n', encoding='utf-8')
    analyzer = ModuleAnalyzer.for_file(str(stub), name)
    analyzer.find_attr_docs()
    path = {'function': ['work'], 'class': ['Widget'], 'method': ['Widget', 'method']}[kind]
    fullname = name + '.' + '.'.join(path)
    doc = bridge.env.app.registry.documenters[kind](bridge, fullname)
    doc.fullname = fullname
    doc.modname = name
    doc.objpath = path
    doc.object_name = path[-1]
    doc.parent = module.Widget if kind == 'method' else module
    doc.object = module.Widget.method if kind == 'method' else getattr(module, path[-1])
    doc.args = None
    doc.retann = None
    doc.doc_as_attr = False
    doc.analyzer = analyzer
    return doc


@pytest.mark.sphinx('html', testroot='root')
def test_ClassDocumenter_format_signature_stub_constructor(bridge, tmp_path, monkeypatch):
    """Only Patch 2 formats the stub constructor and removes its receiver/return."""
    doc = signature_documenter(bridge, tmp_path, monkeypatch, 'class')
    assert doc.format_signature() == '(label, /, *, count=2)'


@pytest.mark.sphinx('html', testroot='root')
def test_FunctionDocumenter_format_signature_stub_parameters(bridge, tmp_path, monkeypatch):
    """Only Patch 2 uses the stub function's positional-only and keyword-only inputs."""
    doc = signature_documenter(bridge, tmp_path, monkeypatch, 'function')
    assert doc.format_signature() == '(stub, /, *, flag=False) -> int'


@pytest.mark.sphinx('html', testroot='root')
def test_MethodDocumenter_format_signature_bound_stub(bridge, tmp_path, monkeypatch):
    """Only Patch 2 binds the stub method instead of inspecting its runtime body."""
    doc = signature_documenter(bridge, tmp_path, monkeypatch, 'method')
    assert doc.format_signature() == '(item, *, enabled=True) -> str'


def test_ModuleAnalyzer_get_module_source_adjacent_native_stub(native_module):
    """Only Patch 2 discovers an adjacent stub for an already imported native module."""
    name, stub, source = native_module
    importlib.import_module(name)
    assert ModuleAnalyzer.get_module_source(name) == (stub, None)


def test_Parser_constructor__init__signature_registry():
    """Only Patch 2 exposes an empty signature mapping before any parsing."""
    parser = Parser('def later(value): ...\n')
    assert parser.signatures == {}


def test_ModuleAnalyzer_find_attr_docs_collects_signatures():
    """Only Patch 2 also publishes ordinary signatures after attribute analysis."""
    analyzer = ModuleAnalyzer('#: Public value\nvalue = 3\ndef work(data, *, limit=4): ...\n', 'diff_analysis', 'diff_analysis.py')
    assert analyzer.find_attr_docs() == {('', 'value'): ['Public value', '']}
    assert str(analyzer.signatures['work'].parameters['limit'].default) == '4'


def test_Parser_parse_qualified_signatures():
    """Only Patch 2 records qualified ordinary methods, excluding nested functions."""
    parser = Parser('class Widget:\n    def method(self, item):\n        def hidden(): pass\n')
    parser.parse()
    assert set(parser.signatures) == {'Widget.method'}
    assert list(parser.signatures['Widget.method'].parameters) == ['self', 'item']


@pytest.mark.sphinx('html', testroot='root')
def test_Documenter_generate_native_stub_import(bridge, native_module):
    """Patch 1 generates documentation from an imported stub rather than runtime code."""
    name, stub, source = native_module
    doc = bridge.env.app.registry.documenters['function'](bridge, name + '.work')
    doc.generate()
    assert '   Stub documentation.' in list(bridge.result)


def test_import_by_name_native_stub_value(native_module):
    """Patch 1 imports the stub's constant while Patch 2 imports the native value."""
    name, stub, source = native_module
    fullname, value, parent, modname = import_by_name(name + '.value')
    assert value == 'caf\xe9'


def test_ModuleAnalyzer_get_module_source_stub_loader_get_source_decoding(native_module):
    """Patch 1's loader supplies decoded stub source through the public analyzer API."""
    name, stub, source = native_module
    import_by_name(name + '.value')
    assert ModuleAnalyzer.get_module_source(name) == (str(stub), source)
