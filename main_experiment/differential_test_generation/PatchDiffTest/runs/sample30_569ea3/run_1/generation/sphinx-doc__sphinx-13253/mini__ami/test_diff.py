"""Behavioral distinctions between native-stub support patches."""

import sys
import types
from importlib.machinery import EXTENSION_SUFFIXES

import pytest

from sphinx.errors import PycodeError
from sphinx.pycode import ModuleAnalyzer
from sphinx.pycode.parser import Parser
from sphinx.testing.util import SphinxTestApp
from tests.test_extensions.test_ext_autodoc import make_directive_bridge


STUB = '''\
def f(x: int) -> str: ...
class C:
    def __init__(self, size: int = 5) -> None: ...
    def method(self, item: str) -> bool: ...
    @staticmethod
    def static(first: int, second: str) -> bool: ...
'''


@pytest.fixture
def native_module(tmp_path, monkeypatch, request):
    name = 'stub_' + request.node.name
    module = types.ModuleType(name)
    module.__file__ = str(tmp_path / (name + EXTENSION_SUFFIXES[0]))
    module.__loader__ = None
    exec(
        'def f(*args, **kwargs): pass\n'
        'class C:\n'
        '    def __init__(self, *args, **kwargs): pass\n'
        '    def method(self, *args, **kwargs): pass\n'
        '    @staticmethod\n'
        '    def static(*args, **kwargs): pass\n',
        vars(module),
    )
    (tmp_path / (name + '.pyi')).write_text(STUB, encoding='utf-8')
    monkeypatch.setitem(sys.modules, name, module)
    return module


@pytest.fixture
def sphinx_app_factory(tmp_path):
    apps = []

    def create(typehints='signature', index='Title\n=====\n'):
        src = tmp_path / 'docs'
        src.mkdir()
        (src / 'conf.py').write_text(
            "extensions = ['sphinx.ext.autodoc']\n"
            f'autodoc_typehints = {typehints!r}\n',
            encoding='utf-8',
        )
        (src / 'index.rst').write_text(index, encoding='utf-8')
        app = SphinxTestApp(srcdir=src, buildername='dummy')
        apps.append(app)
        return app

    yield create
    for app in apps:
        app.cleanup()


def documenter_for(app, module, kind, path, source=STUB):
    bridge = make_directive_bridge(app.env)
    doc = app.registry.documenters[kind](bridge, module.__name__ + '.' + path)
    doc.fullname = module.__name__ + '.' + path
    doc.objpath = path.split('.')
    parent = module
    for component in doc.objpath[:-1]:
        parent = getattr(parent, component)
    doc.parent = parent
    doc.object_name = doc.objpath[-1]
    doc.object = getattr(parent, doc.object_name)
    doc.doc_as_attr = False
    doc.analyzer = ModuleAnalyzer.for_string(
        source, module.__name__, module.__file__ + '.pyi'
    )
    doc.analyzer.find_attr_docs()
    return doc


def test_ClassDocumenter_format_signature_new_fallback(native_module, sphinx_app_factory):
    """Patch 2 uses stub __new__ and omits its receiver and return type."""
    doc = documenter_for(
        sphinx_app_factory(), native_module, 'class', 'C',
        'class C:\n    def __new__(cls, token: bytes) -> C: ...\n',
    )
    assert doc.format_signature() == '(token: bytes)'


def test_FunctionDocumenter_format_signature_plain_stub(native_module, sphinx_app_factory):
    """Patch 2 uses a non-overloaded stub function's annotated signature."""
    doc = documenter_for(sphinx_app_factory(), native_module, 'function', 'f')
    assert doc.format_signature() == '(x: int) -> str'


def test_MethodDocumenter_format_signature_static(native_module, sphinx_app_factory):
    """Patch 2 retains the first parameter of a stub-backed static method."""
    doc = documenter_for(sphinx_app_factory(), native_module, 'method', 'C.static')
    assert doc.format_signature() == '(first: int, second: str) -> bool'


def test_ModuleAnalyzer_get_module_source_dotted_basename(native_module, tmp_path):
    """Patch 2 removes the native suffix without truncating the dotted basename."""
    name = native_module.__name__
    native_module.__file__ = str(tmp_path / (name + '.extra' + EXTENSION_SUFFIXES[0]))
    stub = tmp_path / (name + '.extra.pyi')
    stub.write_text('new: str\n', encoding='utf-8')
    filename, source = ModuleAnalyzer.get_module_source(name)
    assert (str(filename), source) == (str(stub), None)


def test_ModuleAnalyzer_get_module_source_unknown_suffix(native_module, tmp_path):
    """Patch 2 rejects unknown suffixes even when a sibling stub exists."""
    native_module.__file__ = str(tmp_path / (native_module.__name__ + '.native'))
    with pytest.raises(PycodeError, match='source is not a .py file:'):
        ModuleAnalyzer.get_module_source(native_module.__name__)


def test_Parser__init__signature_mapping():
    """Patch 2 initializes a public empty signature mapping before parsing."""
    parser = Parser(STUB)
    assert parser.signatures == {}


def test_ModuleAnalyzer_find_attr_docs_publishes_signatures(native_module):
    """Patch 2 publishes parsed constructor parameter defaults during analysis."""
    analyzer = ModuleAnalyzer.for_string(
        STUB, native_module.__name__, native_module.__file__ + '.pyi'
    )
    analyzer.find_attr_docs()
    assert repr(analyzer.signatures['C.__init__'].parameters['size'].default) == '5'


def test_Parser_parse_qualified_signatures():
    """Patch 2 collects ordinary functions and class methods by qualified name."""
    parser = Parser(STUB)
    parser.parse()
    assert set(parser.signatures) == {'f', 'C.__init__', 'C.method', 'C.static'}


def test_ClassDocumenter_generate_stub_init(native_module, sphinx_app_factory):
    """Patch 2 generates the class directive from the adjacent stub's __init__."""
    app = sphinx_app_factory()
    bridge = make_directive_bridge(app.env)
    doc = app.registry.documenters['class'](bridge, native_module.__name__ + '.C')
    doc.generate()
    assert list(bridge.result) == [
        '', '.. py:class:: C(size: int = 5)',
        '   :module: ' + native_module.__name__, '',
    ]


def test_Builder_read_stub_function_without_typehints(native_module, sphinx_app_factory):
    """Patch 2 reads stub parameter names even with type annotations disabled."""
    name = native_module.__name__
    app = sphinx_app_factory(
        typehints='none',
        index=f'Title\n=====\n\n.. autofunction:: {name}.f\n',
    )
    app.builder.read()
    assert app.env.get_doctree('index').astext() == f'Title\n\n\n\n{name}.f(x)\n\n'


def test_Documenter_generate_bound_stub_method(native_module, sphinx_app_factory):
    """Patch 2 generates a bound method directive without the stub's self."""
    app = sphinx_app_factory()
    bridge = make_directive_bridge(app.env)
    doc = app.registry.documenters['method'](bridge, native_module.__name__ + '.C.method')
    doc.generate()
    assert list(bridge.result) == [
        '', '.. py:method:: C.method(item: str) -> bool',
        '   :module: ' + native_module.__name__, '',
    ]
