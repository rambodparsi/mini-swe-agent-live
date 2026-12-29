"""Behavioral differences between executable stubs and source-only stubs."""

import importlib.abc
import importlib.machinery
import importlib.util
import sys
import types

import pytest
from docutils.utils import new_document

from sphinx.ext.autodoc import (
    ClassDocumenter,
    FunctionDocumenter,
    MethodDocumenter,
    Options,
)
from sphinx.ext.autodoc.directive import DocumenterBridge
from sphinx.ext.autosummary import import_by_name
from sphinx.pycode import ModuleAnalyzer
from sphinx.pycode.parser import Parser


APP = pytest.mark.sphinx(
    'html', testroot='root',
    confoverrides={'extensions': ['sphinx.ext.autodoc']},
)


def documenter_bridge(app):
    document = new_document('test')
    document.settings.tab_width = 8
    state = types.SimpleNamespace(document=document)
    return DocumenterBridge(app.env, None, Options(), 0, state)


@pytest.fixture
def stubbed_module(monkeypatch):
    name = 'diff_signature_example'
    module = types.ModuleType(name)
    exec(
        'def run(runtime=0): pass\n'
        'class Item:\n'
        ' def __init__(self, runtime=0): pass\n'
        ' def method(self, runtime=0): pass\n',
        module.__dict__,
    )
    monkeypatch.setitem(sys.modules, name, module)
    analyzer = ModuleAnalyzer.for_string(
        'def run(value: int, *, enabled: bool = True) -> str: ...\n'
        'class Item:\n'
        ' def __init__(self, size: int) -> None: ...\n'
        ' def method(self, text: str, /) -> bool: ...\n',
        name,
        'example.pyi',
    )
    analyzer.find_attr_docs()
    return module, analyzer


def make_documenter(app, kind, module, analyzer):
    cls, objpath = {
        'function': (FunctionDocumenter, ['run']),
        'class': (ClassDocumenter, ['Item']),
        'method': (MethodDocumenter, ['Item', 'method']),
    }[kind]
    fullname = module.__name__ + '.' + '.'.join(objpath)
    documenter = cls(documenter_bridge(app), fullname)
    documenter.modname = module.__name__
    documenter.objpath = objpath
    documenter.fullname = fullname
    documenter.object_name = objpath[-1]
    documenter.parent = module.Item if kind == 'method' else module
    documenter.object = getattr(documenter.parent, objpath[-1])
    documenter.doc_as_attr = False
    documenter.args = None
    documenter.retann = None
    documenter.analyzer = analyzer
    return documenter


@APP
def test_ClassDocumenter_format_signature_stub_constructor(app, stubbed_module):
    """Patch 2 uses the stub constructor without self or its return annotation."""
    module, analyzer = stubbed_module
    documenter = make_documenter(app, 'class', module, analyzer)
    assert documenter.format_signature() == '(size: int)'


@APP
def test_FunctionDocumenter_format_signature_stub_keywords(app, stubbed_module):
    """Patch 2 uses the stub's annotated keyword-only function parameters."""
    module, analyzer = stubbed_module
    documenter = make_documenter(app, 'function', module, analyzer)
    assert documenter.format_signature() == '(value: int, *, enabled: bool = True) -> str'


@APP
def test_MethodDocumenter_format_signature_stub_bound_method(app, stubbed_module):
    """Patch 2 binds the stub method while preserving its positional-only marker."""
    module, analyzer = stubbed_module
    documenter = make_documenter(app, 'method', module, analyzer)
    assert documenter.format_signature() == '(text: str, /) -> bool'


def test_Parser_init_empty_signatures():
    """Patch 2 exposes an empty signature mapping even before parsing."""
    parser = Parser('')
    assert parser.signatures == {}


def test_Parser_parse_class_qualified_signature():
    """Patch 2 collects non-overloaded method signatures under qualified names."""
    parser = Parser('class Item:\n def method(self, value: int = 4) -> str: ...\n')
    parser.parse()
    assert str(parser.signatures['Item.method']) == "(self, value: 'int' = 4) -> 'str'"


def test_ModuleAnalyzer_find_attr_docs_collects_signatures():
    """Patch 2 publishes function signatures during attribute-doc analysis."""
    analyzer = ModuleAnalyzer.for_string(
        '#: counter\ncount = 1\ndef process(data: bytes, /) -> int: ...\n',
        'diff_analysis',
    )
    assert analyzer.find_attr_docs() == {('', 'count'): ['counter', '']}
    assert str(analyzer.signatures['process']) == "(data: 'bytes', /) -> 'int'"


@pytest.fixture
def native_module(tmp_path, monkeypatch):
    """Provide an external loader with a native origin and an adjacent stub."""
    name = 'diff_native_example'
    origin = tmp_path / (name + importlib.machinery.EXTENSION_SUFFIXES[0])
    stub = tmp_path / (name + '.pyi')
    stub.write_text('def answer(stub_value: int) -> str: ...\n', encoding='utf-8')

    class NativeLoader(importlib.abc.Loader):
        def create_module(self, spec):
            return None

        def exec_module(self, module):
            exec(
                'def answer(runtime_value=0):\n'
                ' "runtime documentation"\n'
                ' return "runtime"\n',
                module.__dict__,
            )

    class NativeFinder(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if fullname == name:
                return importlib.util.spec_from_file_location(
                    fullname, origin, loader=NativeLoader(),
                )
            return None

    monkeypatch.setattr(sys, 'meta_path', [NativeFinder(), *sys.meta_path])
    yield name, stub
    sys.modules.pop(name, None)


def test_ModuleAnalyzer_get_module_source_adjacent_native_stub(native_module):
    """Patch 2 finds a stub beside an ABI-tagged native module filename."""
    name, stub = native_module
    assert ModuleAnalyzer.get_module_source(name) == (stub, None)


def test_import_by_name_preserves_runtime_callable(native_module):
    """Patch 2 imports the runtime callable rather than executing its stub."""
    name, stub = native_module
    fullname, function, parent, modname = import_by_name(name + '.answer')
    assert function(3) == 'runtime'


@APP
def test_Documenter_generate_preserves_runtime_docstring(app, native_module):
    """Patch 2 retains runtime documentation while consulting a native stub."""
    name, stub = native_module
    bridge = documenter_bridge(app)
    documenter = FunctionDocumenter(bridge, name + '.answer')
    documenter.generate()
    assert '   runtime documentation' in bridge.result


def test_StubFileLoader_get_source_decodes_through_ModuleAnalyzer(native_module):
    """Patch 1 supplies decoded, newline-normalized stub source through its loader."""
    name, stub = native_module
    source = '# coding: latin-1\n# café\ndef answer(value): ...\n'
    stub.write_bytes(source.replace('\n', '\r\n').encode('latin-1'))
    import_by_name(name)
    filename, decoded = ModuleAnalyzer.get_module_source(name)
    assert decoded == source
