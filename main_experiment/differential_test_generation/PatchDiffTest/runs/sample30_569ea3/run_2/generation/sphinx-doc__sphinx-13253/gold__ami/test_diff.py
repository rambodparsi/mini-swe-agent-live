import sys
import types
from pathlib import Path

import pytest

from sphinx.ext.autodoc import ClassDocumenter, ModuleDocumenter, Options
from sphinx.ext.autodoc.directive import DocumenterBridge
from sphinx.ext.autosummary import import_by_name
from sphinx.ext.autosummary.generate import generate_autosummary_docs, main
from sphinx.pycode import ModuleAnalyzer


@pytest.fixture
def native_input(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    names = []

    def create(name, source, *, cached=False, runtime=None):
        names.append(name)
        binary = tmp_path / (name + '.so')
        binary.write_bytes(b'')
        stub = tmp_path / (name + '.pyi')
        stub.write_bytes(source if isinstance(source, bytes) else source.encode())
        if cached:
            module = types.ModuleType(name)
            module.__file__ = str(binary)
            if runtime:
                exec(runtime, module.__dict__)
            monkeypatch.setitem(sys.modules, name, module)
        return stub

    yield create
    for name in names:
        sys.modules.pop(name, None)
        ModuleAnalyzer.cache.pop(('module', name), None)


@pytest.fixture
def docs_app(tmp_path, make_app):
    src = tmp_path / 'docs'
    src.mkdir()
    (src / 'conf.py').write_text(
        "extensions = ['sphinx.ext.autodoc', 'sphinx.ext.autosummary']\n"
        "autosummary_generate = False\n", encoding='utf-8'
    )
    (src / 'index.rst').write_text('Test\n====\n', encoding='utf-8')
    return make_app(srcdir=src, buildername='dummy')


def bridge(app):
    from docutils.utils import new_document
    document = new_document('<autodoc-test>')
    document.settings.tab_width = 8
    document.settings.env = app.env
    state = types.SimpleNamespace(document=document)
    return DocumenterBridge(app.env, document.reporter, Options(), 1, state)


def test_get_module_source_native_stub_path(native_input):
    """Only Patch 1 resolves an already-loaded native module to its stub path."""
    stub = native_input('diff_source', 'value: int\n', cached=True)
    filename, source = ModuleAnalyzer.get_module_source('diff_source')
    assert Path(filename) == stub
    assert source is None


def test_for_module_native_attribute_docs(native_input):
    """Only Patch 1 analyzes attribute comments in a loaded native module's stub."""
    native_input('diff_attrs', '#: Documented native counter.\ncounter: int\n', cached=True)
    analyzer = ModuleAnalyzer.for_module('diff_attrs')
    assert analyzer.find_attr_docs() == {('', 'counter'): ['Documented native counter.', '']}


def test_Documenter_generate_stub_module_docstring(native_input, docs_app):
    """Only Patch 2 imports a native stub module to generate its docstring."""
    native_input('diff_documenter', '"""Documentation supplied by a stub."""\n')
    directive = bridge(docs_app)
    documenter = ModuleDocumenter(directive, 'diff_documenter')
    documenter.generate()
    assert '   Documentation supplied by a stub.' in list(directive.result)


def test_import_by_name_stub_function_signature(native_input):
    """Only Patch 2 resolves a callable defined solely in a native stub."""
    import inspect
    native_input('diff_import', 'def convert(value: int, *, base: int = 10) -> str: ...\n')
    name, obj, parent, modname = import_by_name('diff_import.convert')
    assert str(inspect.signature(obj)) == '(value: int, *, base: int = 10) -> str'


def test_StubFileLoader_get_source_encoded_stub(native_input):
    """Patch 2's loader decodes encoding cookies and normalizes source newlines."""
    native_input('diff_encoding', b'# coding: latin-1\r\ndef label():\r\n    """caf\xe9\r\nsecond line"""\r\n')
    _, obj, _, _ = import_by_name('diff_encoding.label')
    assert obj.__doc__ == 'caf\u00e9\nsecond line'


def test_Builder_read_stub_class_documentation(native_input, docs_app):
    """Only Patch 2 renders an autoclass directive from a native stub."""
    native_input('diff_builder', 'class Widget:\n    """Native widget description."""\n')
    (docs_app.srcdir / 'index.rst').write_text(
        'Test\n====\n\n.. autoclass:: diff_builder.Widget\n', encoding='utf-8'
    )
    docs_app.builder.read()
    assert 'Native widget description.' in docs_app.env.get_doctree('index').astext()


def test_generate_autosummary_docs_stub_function(native_input, docs_app):
    """Only Patch 2 generates a function page for a native-stub-only callable."""
    native_input('diff_summary', 'def calculate(value: int) -> int:\n    """Calculate."""\n')
    source = docs_app.srcdir / 'summary.rst'
    source.write_text('.. autosummary::\n   :toctree: generated\n\n   diff_summary.calculate\n', encoding='utf-8')
    output = docs_app.srcdir / 'generated'
    generate_autosummary_docs([str(source)], output_dir=output, app=docs_app)
    content = (output / 'diff_summary.calculate.rst').read_text(encoding='utf-8')
    assert '.. autofunction:: calculate' in content


def test_ClassDocumenter_format_signature_native_overloads(native_input, docs_app):
    """Only Patch 1 retrieves constructor overloads from a cached native stub."""
    native_input(
        'diff_signatures',
        'from typing import overload\nclass Choice:\n'
        '    @overload\n    def __init__(self, value: int) -> None: ...\n'
        '    @overload\n    def __init__(self, value: str, repeat: int = 1) -> None: ...\n',
        cached=True,
        runtime='class Choice:\n    def __init__(self, value): pass\n',
    )
    documenter = ClassDocumenter(bridge(docs_app), 'diff_signatures.Choice')
    documenter.parse_name()
    documenter.import_object()
    assert documenter.format_signature() == '(value: int)\n(value: str, repeat: int = 1)'


def test_main_stub_class_page(native_input, tmp_path):
    """Only Patch 2's autosummary CLI creates a native-stub class page."""
    native_input('diff_cli', 'class Gadget:\n    """A stub gadget."""\n')
    source = tmp_path / 'cli.rst'
    source.write_text('.. autosummary::\n   :toctree: generated\n\n   diff_cli.Gadget\n', encoding='utf-8')
    output = tmp_path / 'cli-output'
    main(['-o', str(output), str(source)])
    assert '.. autoclass:: Gadget' in (output / 'diff_cli.Gadget.rst').read_text(encoding='utf-8')
