import sys
from importlib.machinery import EXTENSION_SUFFIXES
from types import ModuleType

import pytest

from sphinx import addnodes
from sphinx.pycode import ModuleAnalyzer
from sphinx.pycode.parser import Parser
from sphinx.testing.util import SphinxTestApp
from tests.test_extensions.autodoc_util import do_autodoc
from tests.test_extensions.test_ext_autodoc import make_directive_bridge


@pytest.fixture
def native(tmp_path, monkeypatch, request):
    name = 'diff_native_' + request.node.name
    module = ModuleType(name)
    module.__file__ = str(tmp_path / (name + EXTENSION_SUFFIXES[0]))
    module.__loader__ = None
    exec('''
def g(runtime=None):
    """Another function."""
class C:
    """Class documentation."""
    def __init__(self, runtime=None): pass
    def method(self, runtime=None):
        """Instance method."""
    @staticmethod
    def static(runtime=None):
        """Static method."""
class Factory:
    """Factory documentation."""
''', vars(module))
    monkeypatch.setitem(sys.modules, name, module)
    stub = tmp_path / (name + '.pyi')
    stub.write_text('''def g(stub_value: int = 7) -> bool: ...
class C:
    def __init__(self, size: int, *, label: str = 'x') -> None: ...
    def method(self, value: int) -> str: ...
    @staticmethod
    def static(first: int, second: str) -> bool: ...
class Factory:
    def __new__(cls, count: int) -> Factory: ...
''', encoding='utf8')
    return module, stub


@pytest.fixture
def test_app(tmp_path):
    src = tmp_path / 'docs'
    src.mkdir()
    (src / 'conf.py').write_text("extensions = ['sphinx.ext.autodoc']\n", encoding='utf8')
    (src / 'index.rst').write_text('Example\n=======\n', encoding='utf8')
    app = SphinxTestApp(srcdir=src, buildername='dummy')
    try:
        yield app
    finally:
        app.cleanup()


def formatter(app, native, kind, path):
    module, stub = native
    bridge = make_directive_bridge(app.env)
    doc = app.registry.documenters[kind](bridge, module.__name__ + '.' + path)
    doc.fullname = module.__name__ + '.' + path
    doc.objpath = path.split('.')
    doc.object_name = doc.objpath[-1]
    doc.parent = module if len(doc.objpath) == 1 else getattr(module, doc.objpath[0])
    doc.object = getattr(doc.parent, doc.object_name)
    doc.args = None
    doc.retann = None
    doc.doc_as_attr = False
    doc.analyzer = ModuleAnalyzer.for_file(str(stub), module.__name__)
    doc.analyzer.find_attr_docs()
    return doc


def test_ClassDocumenter_format_signature_stub_init(test_app, native):
    """Patch 2 uses the stub constructor and removes self and its return type."""
    doc = formatter(test_app, native, 'class', 'C')
    assert doc.format_signature() == "(size: int, *, label: str = 'x')"


def test_FunctionDocumenter_format_signature_stub_ordinary(test_app, native):
    """Patch 2 uses an ordinary stub function instead of runtime introspection."""
    doc = formatter(test_app, native, 'function', 'g')
    assert doc.format_signature() == '(stub_value: int = 7) -> bool'


def test_MethodDocumenter_format_signature_stub_bound(test_app, native):
    """Patch 2 binds a stub instance method and preserves its annotations."""
    doc = formatter(test_app, native, 'method', 'C.method')
    assert doc.format_signature() == '(value: int) -> str'


def register_module(monkeypatch, name, path):
    module = ModuleType(name)
    module.__file__ = str(path)
    module.__loader__ = None
    monkeypatch.setitem(sys.modules, name, module)


def test_ModuleAnalyzer_get_module_source_non_extension(tmp_path, monkeypatch):
    """Patch 1 permits a stub beside an unrecognized non-Python suffix."""
    path = tmp_path / 'resource.data'
    (tmp_path / 'resource.pyi').write_text('x: int\n', encoding='utf8')
    register_module(monkeypatch, 'diff_resource', path)
    assert ModuleAnalyzer.get_module_source('diff_resource') == (str(tmp_path / 'resource.pyi'), None)


def test_ModuleAnalyzer_get_module_source_dotted_native(tmp_path, monkeypatch):
    """Patch 2 preserves dots before the recognized extension suffix."""
    path = tmp_path / ('component.part' + EXTENSION_SUFFIXES[0])
    stub = tmp_path / 'component.part.pyi'
    stub.write_text('x: int\n', encoding='utf8')
    register_module(monkeypatch, 'diff_dotted', path)
    assert ModuleAnalyzer.get_module_source('diff_dotted') == (str(stub), None)


def test_Parser_init_signatures():
    """Patch 2 exposes an empty signature collection before parsing."""
    parser = Parser('def f(x): ...\n')
    assert parser.signatures == {}


def test_ModuleAnalyzer_find_attr_docs_populates_signatures():
    """Patch 2 propagates parsed signatures when attribute docs trigger analysis."""
    analyzer = ModuleAnalyzer.for_string('#: A counter\ncount = 1\ndef f(x: int) -> str: ...\n', 'diff_analyzer')
    assert analyzer.find_attr_docs() == {('', 'count'): ['A counter', '']}
    assert list(analyzer.signatures['f'].parameters) == ['x']


def test_Parser_parse_qualified_signatures():
    """Patch 2 records async methods but excludes function-local definitions."""
    parser = Parser('''def outer(x):
    def inner(hidden): pass
class C:
    async def work(self, value: int) -> str: ...
''')
    parser.parse()
    assert set(parser.signatures) == {'outer', 'C.work'}
    assert list(parser.signatures['C.work'].parameters) == ['self', 'value']


def test_ClassDocumenter_generate_stub_new(test_app, native):
    """Patch 2 generates a class directive from a stub-only __new__."""
    result = do_autodoc(test_app, 'class', native[0].__name__ + '.Factory', {})
    assert '.. py:class:: Factory(count: int)' in list(result)


def test_Builder_read_stub_function_without_annotations(test_app, native):
    """Patch 2 reads stub parameter names and defaults even with hints disabled."""
    test_app.config.autodoc_typehints = 'none'
    (test_app.srcdir / 'index.rst').write_text(
        'Example\n=======\n\n.. autofunction:: ' + native[0].__name__ + '.g\n', encoding='utf8')
    test_app.builder.read()
    tree = test_app.env.get_doctree('index')
    signatures = [node.astext() for node in tree.findall(addnodes.desc_signature)]
    assert signatures == [native[0].__name__ + '.g(stub_value=7)']


def test_Documenter_generate_stub_staticmethod(test_app, native):
    """Patch 2 preserves the first parameter of a stub static method."""
    result = do_autodoc(test_app, 'method', native[0].__name__ + '.C.static', {})
    assert '.. py:method:: C.static(first: int, second: str) -> bool' in list(result)
