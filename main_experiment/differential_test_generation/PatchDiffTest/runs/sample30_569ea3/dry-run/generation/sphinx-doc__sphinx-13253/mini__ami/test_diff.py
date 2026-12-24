import sys
from importlib.machinery import EXTENSION_SUFFIXES
from types import ModuleType

import pytest

from sphinx import addnodes
from sphinx.errors import PycodeError
from sphinx.pycode import ModuleAnalyzer
from sphinx.pycode.parser import Parser
from tests.test_extensions.autodoc_util import do_autodoc
from tests.test_extensions.test_ext_autodoc import make_directive_bridge


def install_module(monkeypatch, name, filename, source=''):
    module = ModuleType(name)
    module.__file__ = str(filename)
    exec(source, module.__dict__)
    monkeypatch.setitem(sys.modules, name, module)
    return module


def test_get_module_source_direct_stub(tmp_path, monkeypatch):
    """Patch 2 accepts a dotted .pyi path without trying a shortened basename."""
    path = tmp_path / 'direct.component.pyi'
    path.write_text('def f(x: int) -> str: ...\n', encoding='utf8')
    install_module(monkeypatch, 'diff_direct_stub', path)
    assert ModuleAnalyzer.get_module_source('diff_direct_stub') == (str(path), None)


def test_get_module_source_unrecognized_suffix(tmp_path, monkeypatch):
    """Patch 2 rejects non-extension suffixes even when a sibling stub exists."""
    path = tmp_path / 'unrecognized.native'
    path.with_suffix('.pyi').write_text('value: int\n', encoding='utf8')
    install_module(monkeypatch, 'diff_unrecognized', path)
    with pytest.raises(PycodeError):
        ModuleAnalyzer.get_module_source('diff_unrecognized')


def test_get_module_source_dotted_basename(tmp_path, monkeypatch):
    """Patch 2 preserves dots in the basename when locating an extension stub."""
    path = tmp_path / ('dotted.component' + EXTENSION_SUFFIXES[0])
    expected = tmp_path / 'dotted.component.pyi'
    expected.write_text('correct: int\n', encoding='utf8')
    (tmp_path / 'dotted.pyi').write_text('other: str\n', encoding='utf8')
    install_module(monkeypatch, 'diff_dotted', path)
    assert ModuleAnalyzer.get_module_source('diff_dotted') == (str(expected), None)


def test_Parser__init__empty_signatures():
    """Patch 2 initializes a public empty signature collection before parsing."""
    parser = Parser('def f(x): pass\n')
    assert parser.signatures == {}


def test_Parser_parse_collects_scoped_signatures():
    """Patch 2 records ordinary functions and methods but not nested functions."""
    parser = Parser(
        'def outer(a: int = 1) -> str:\n'
        '    def inner(hidden): pass\n'
        '    return ""\n'
        'class C:\n'
        '    def method(self, *, flag: bool = False) -> None: ...\n'
    )
    parser.parse()
    assert {key: str(sig) for key, sig in parser.signatures.items()} == {
        'outer': "(a: 'int' = 1) -> 'str'",
        'C.method': "(self, *, flag: 'bool' = False) -> 'None'",
    }


def test_find_attr_docs_publishes_signatures(tmp_path):
    """Patch 2's lazy attribute analysis also publishes parsed function signatures."""
    path = tmp_path / 'attributes.py'
    path.write_text('#: A documented value.\nvalue = 1\ndef convert(x: int) -> str: ...\n', encoding='utf8')
    analyzer = ModuleAnalyzer.for_file(str(path), 'diff_attributes')
    assert analyzer.find_attr_docs() == {('', 'value'): ['A documented value.', '']}
    assert str(analyzer.signatures['convert']) == "(x: 'int') -> 'str'"


@pytest.fixture
def native_module(tmp_path, monkeypatch, request):
    name = 'diff_native_' + request.node.name
    path = tmp_path / (name + EXTENSION_SUFFIXES[0])
    source = '''
def plain(runtime):
    """An ordinary function."""
class Widget:
    """A widget."""
    def __init__(self, runtime): pass
    def method(self, runtime):
        """Run an operation."""
    @staticmethod
    def static(runtime):
        """Run a static operation."""
class Allocated:
    def __new__(cls, runtime): return super().__new__(cls)
'''
    module = install_module(monkeypatch, name, path, source)
    stub = tmp_path / (name + '.pyi')
    stub.write_text('''def plain(source: int) -> str: ...
class Widget:
    def __init__(self, size: int = 3) -> None: ...
    def method(self, payload: bytes, *, strict: bool = False) -> int: ...
    @staticmethod
    def static(token: str) -> bool: ...
class Allocated:
    def __new__(cls, capacity: int) -> Allocated: ...
''', encoding='utf8')
    monkeypatch.delenv('SPHINX_AUTODOC_RELOAD_MODULES', raising=False)
    return module, stub


def documenter_for(app, native_module, kind, objpath):
    module, stub = native_module
    inst = app.registry.documenters[kind](
        make_directive_bridge(app.env), module.__name__ + '.' + objpath
    )
    assert inst.parse_name()
    assert inst.import_object()
    inst.analyzer = ModuleAnalyzer.for_file(str(stub), module.__name__)
    inst.analyzer.find_attr_docs()
    return inst


@pytest.mark.sphinx('html', testroot='root')
def test_ClassDocumenter_format_signature_new(app, native_module):
    """Patch 2 obtains an allocation-only class signature from its stub."""
    inst = documenter_for(app, native_module, 'class', 'Allocated')
    assert inst.format_signature() == '(capacity: int)'


@pytest.mark.sphinx('html', testroot='root')
def test_FunctionDocumenter_format_signature_ordinary(app, native_module):
    """Patch 2 formats an ordinary stub function instead of its live signature."""
    inst = documenter_for(app, native_module, 'function', 'plain')
    assert inst.format_signature() == '(source: int) -> str'


@pytest.mark.sphinx('html', testroot='root')
def test_MethodDocumenter_format_signature_static(app, native_module):
    """Patch 2 uses the stub static-method signature without removing its argument."""
    inst = documenter_for(app, native_module, 'method', 'Widget.static')
    assert inst.format_signature() == '(token: str) -> bool'


@pytest.mark.sphinx('html', testroot='root')
def test_ClassDocumenter_generate_constructor(app, native_module):
    """Patch 2 emits a stub constructor in the generated class directive."""
    module, stub = native_module
    result = do_autodoc(app, 'class', module.__name__ + '.Widget')
    assert '.. py:class:: Widget(size: int = 3)' in result


@pytest.mark.sphinx('html', testroot='root')
def test_Documenter_generate_bound_method(app, native_module):
    """Patch 2 emits a stub bound-method signature with self removed."""
    module, stub = native_module
    result = do_autodoc(app, 'method', module.__name__ + '.Widget.method')
    assert '.. py:method:: Widget.method(payload: bytes, *, strict: bool = False) -> int' in result


@pytest.mark.sphinx('dummy', testroot='root', freshenv=True,
                    confoverrides={'autodoc_typehints': 'none'})
def test_Builder_read_stub_function(app, native_module):
    """Patch 2 reads stub parameters while honoring disabled signature type hints."""
    module, stub = native_module
    (app.srcdir / 'stub_signature.txt').write_text(
        'Stub signature\n==============\n\n.. autofunction:: ' + module.__name__ + '.plain\n',
        encoding='utf8',
    )
    app.builder.read()
    tree = app.env.get_doctree('stub_signature')
    parameters = [node.astext() for node in tree.findall(addnodes.desc_parameter)]
    assert parameters == ['source']
