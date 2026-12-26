import importlib.abc
import importlib.machinery
import sys
import types

import pytest

from sphinx.ext.autodoc import (
    ClassDocumenter, FunctionDocumenter, MethodDocumenter,
)
from tests.test_extensions.test_ext_autodoc import make_directive_bridge
from sphinx.ext.autosummary import import_by_name
from sphinx.pycode import ModuleAnalyzer
from sphinx.pycode.parser import Parser


@pytest.fixture
def bridge(app):
    app.setup_extension('sphinx.ext.autodoc')
    return make_directive_bridge(app.env)


def stub_documenter(bridge, monkeypatch, cls, source, obj, path, parent):
    name = 'diff_stub_signatures'
    module = types.ModuleType(name)
    monkeypatch.setitem(sys.modules, name, module)
    analyzer = ModuleAnalyzer.for_string(source, name, name + '.pyi')
    analyzer.find_attr_docs()
    doc = cls(bridge, name + '.' + '.'.join(path))
    doc.fullname = name + '.' + '.'.join(path)
    doc.modname = name
    doc.objpath = path
    doc.object_name = path[-1]
    doc.object = obj
    doc.parent = parent
    doc.analyzer = analyzer
    doc.args = None
    doc.retann = None
    doc.doc_as_attr = False
    return doc


def test_ClassDocumenter_format_signature_stub_constructor(bridge, monkeypatch):
    """Stub constructors replace runtime parameters and omit self and return."""
    class Widget:
        def __init__(self, runtime):
            pass
    doc = stub_documenter(
        bridge, monkeypatch, ClassDocumenter,
        'class Widget:\n    def __init__(self, count: int = 3) -> None: ...\n',
        Widget, ['Widget'], sys.modules[__name__],
    )
    assert doc.format_signature() == '(count: int = 3)'


def test_FunctionDocumenter_format_signature_plain_stub(bridge, monkeypatch):
    """An ordinary stub signature replaces different runtime parameters."""
    def convert(runtime):
        pass
    doc = stub_documenter(
        bridge, monkeypatch, FunctionDocumenter,
        'def convert(value: int) -> str: ...\n',
        convert, ['convert'], sys.modules[__name__],
    )
    assert doc.format_signature() == '(value: int) -> str'


def test_MethodDocumenter_format_signature_static_stub(bridge, monkeypatch):
    """Static stub methods retain their first parameter and use stub annotations."""
    class Widget:
        @staticmethod
        def build(runtime):
            pass
    doc = stub_documenter(
        bridge, monkeypatch, MethodDocumenter,
        'class Widget:\n    @staticmethod\n    def build(size: int) -> str: ...\n',
        Widget.build, ['Widget', 'build'], Widget,
    )
    assert doc.format_signature() == '(size: int) -> str'


def test_ModuleAnalyzer_get_module_source_native_sidecar(tmp_path, monkeypatch):
    """ABI-tagged native origins can resolve to adjacent stub source."""
    name = 'diff_native_source'
    module = types.ModuleType(name)
    module.__file__ = str(tmp_path / (name + importlib.machinery.EXTENSION_SUFFIXES[0]))
    stub = tmp_path / (name + '.pyi')
    stub.write_text('answer: int\n', encoding='utf-8')
    monkeypatch.setitem(sys.modules, name, module)
    filename, source = ModuleAnalyzer.get_module_source(name)
    assert (str(filename), source) == (str(stub), None)


def test_Parser_init_empty_signatures():
    """An unparsed parser exposes an empty public signature collection."""
    parser = Parser('')
    assert parser.signatures == {}


def test_ModuleAnalyzer_find_attr_docs_populates_signatures():
    """Lazy attribute analysis also makes ordinary function signatures available."""
    analyzer = ModuleAnalyzer.for_string(
        '#: constant\nVALUE = 1\ndef scale(amount: int) -> str: ...\n',
        'diff_analyzed',
    )
    analyzer.find_attr_docs()
    assert str(analyzer.signatures['scale']) == "(amount: 'int') -> 'str'"


def test_Parser_parse_qualified_method_signatures():
    """Parsing records qualified methods, but not local nested functions."""
    parser = Parser(
        'class Widget:\n'
        '    def run(self, count: int = 2) -> str:\n'
        '        def local(hidden): pass\n'
        '        return ""\n'
    )
    parser.parse()
    assert {key: str(value) for key, value in parser.signatures.items()} == {
        'Widget.run': "(self, count: 'int' = 2) -> 'str'"
    }


class NativeLoader(importlib.abc.Loader):
    def create_module(self, spec):
        return None

    def exec_module(self, module):
        module.answer = 42
        module.__doc__ = 'Runtime native documentation.'

    def get_source(self, fullname):
        return None


@pytest.fixture
def native_module(tmp_path, monkeypatch):
    name = 'diff_external_native'
    origin = str(tmp_path / (name + importlib.machinery.EXTENSION_SUFFIXES[0]))
    source = '# coding: latin-1\n#: caf\xe9\nanswer: int\n'
    (tmp_path / (name + '.pyi')).write_bytes(source.encode('latin-1'))

    class Finder(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if fullname == name:
                return importlib.machinery.ModuleSpec(name, NativeLoader(), origin=origin)
            return None

    monkeypatch.setattr(sys, 'meta_path', [Finder(), *sys.meta_path])
    monkeypatch.delitem(sys.modules, name, raising=False)
    yield name, source
    sys.modules.pop(name, None)


def test_Documenter_generate_native_runtime(bridge, native_module):
    """Generation can import and document runtime native modules with sidecars."""
    name, _ = native_module
    from sphinx.ext.autodoc import ModuleDocumenter
    doc = ModuleDocumenter(bridge, name)
    doc.generate()
    assert '   Runtime native documentation.' in list(bridge.result)


def test_import_by_name_native_member(native_module):
    """Autosummary imports runtime native members despite a sidecar stub."""
    name, _ = native_module
    result = import_by_name(name + '.answer')
    assert (result[0], result[1], result[3]) == (name + '.answer', 42, name)


def test_StubFileLoader_get_source_decodes_sidecar(native_module):
    """The selected module loader exposes decoded stub text via get_source."""
    name, source = native_module
    try:
        import_by_name(name)
    except ImportError:
        pass
    module = sys.modules[name]
    assert module.__loader__.get_source(name) == source
