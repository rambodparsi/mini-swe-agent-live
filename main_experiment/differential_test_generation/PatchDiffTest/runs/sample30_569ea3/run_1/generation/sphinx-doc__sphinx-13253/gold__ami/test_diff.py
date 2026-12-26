import importlib
import importlib.abc
import importlib.util
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from sphinx.ext.autodoc import ClassDocumenter, Options
from sphinx.ext.autodoc.directive import DocumenterBridge
from sphinx.ext.autosummary import import_by_name
from sphinx.ext.autosummary.generate import generate_autosummary_docs, main
from sphinx.pycode import ModuleAnalyzer
from tests.test_extensions.autodoc_util import do_autodoc


STUB_SOURCE = '''# coding: latin-1
"""Résumé stub documentation."""
from typing import overload

#: Stub attribute documentation.
answer: int = 42

def stub_only(value: int = 7) -> str:
    """Résumé function from the companion stub."""
    ...

class Dialect:
    def __init__(self, delimiter: str): ...
'''


@pytest.fixture
def native_stub(tmp_path, monkeypatch):
    original = importlib.util.find_spec('_csv')
    folder = tmp_path / 'native'
    folder.mkdir()
    shutil.copyfile(original.origin, folder / Path(original.origin).name)
    stub = folder / '_csv.pyi'
    stub.write_bytes(STUB_SOURCE.replace('\n', '\r\n').encode('latin-1'))
    previous = sys.modules.pop('_csv', None)
    monkeypatch.syspath_prepend(str(folder))
    importlib.invalidate_caches()
    try:
        yield stub
    finally:
        sys.modules.pop('_csv', None)
        if previous is not None:
            sys.modules['_csv'] = previous


@pytest.mark.sphinx('dummy', testroot='root', confoverrides={
    'extensions': ['sphinx.ext.autodoc', 'sphinx.ext.autosummary'],
    'autosummary_generate': False,
})
def test_Documenter_generate_stub_function(app, native_stub):
    """Only Patch 2 generates documentation from a fresh native module's stub."""
    result = do_autodoc(app, 'function', '_csv.stub_only')
    assert '   Résumé function from the companion stub.' in list(result)


def test_import_by_name_stub_member(native_stub):
    """Only Patch 2 resolves members present solely in the companion stub."""
    name, obj, parent, modname = import_by_name('_csv.stub_only')
    assert (name, obj.__name__, parent.__name__, modname) == (
        '_csv.stub_only', 'stub_only', '_csv', '_csv',
    )


def test_get_module_source_cached_native(native_stub):
    """Only Patch 1 finds a stub for a native module imported normally."""
    importlib.import_module('_csv')
    filename, source = ModuleAnalyzer.get_module_source('_csv')
    assert (str(filename), source) == (str(native_stub), None)


def test_get_module_source_StubFileLoader_get_source_decoding(native_stub):
    """Patch 2's stub loader decodes coding cookies and normalizes newlines."""
    import_by_name('_csv')
    filename, source = ModuleAnalyzer.get_module_source('_csv')
    assert (str(filename), source) == (str(native_stub), STUB_SOURCE)


def test_for_module_native_attribute_docs(native_stub):
    """Only Patch 1 analyzes an already imported native module's stub comments."""
    importlib.import_module('_csv')
    analyzer = ModuleAnalyzer.for_module('_csv')
    assert analyzer.find_attr_docs()[('', 'answer')] == [
        'Stub attribute documentation.', '',
    ]


@pytest.mark.sphinx('dummy', testroot='root', confoverrides={
    'extensions': ['sphinx.ext.autodoc'],
})
def test_Builder_read_stub_docstring(app, native_stub):
    """Only Patch 2 puts a stub-only function's documentation in the doctree."""
    (app.srcdir / 'index.txt').write_text(
        'Native stub\n===========\n\n.. autofunction:: _csv.stub_only\n',
        encoding='utf-8',
    )
    app.builder.read()
    assert 'Résumé function from the companion stub.' in app.env.get_doctree('index').astext()


@pytest.mark.sphinx('dummy', testroot='root', confoverrides={
    'extensions': ['sphinx.ext.autosummary'],
    'autosummary_generate': False,
})
def test_generate_autosummary_docs_stub_function(app, native_stub, tmp_path):
    """Only Patch 2 writes an autosummary page for a stub-only function."""
    source = tmp_path / 'summary.rst'
    source.write_text('.. autosummary::\n   :toctree: generated\n\n   _csv.stub_only\n', encoding='utf-8')
    output = tmp_path / 'generated'
    generate_autosummary_docs([str(source)], output_dir=output, app=app)
    page = output / '_csv.stub_only.rst'
    assert page.is_file()
    assert '.. autofunction:: stub_only' in page.read_text(encoding='utf-8')


def test_main_native_module_members(native_stub, tmp_path):
    """Only Patch 2's CLI module summary lists the stub-only function."""
    source = tmp_path / 'summary.rst'
    source.write_text('.. autosummary::\n   :toctree: generated\n\n   _csv\n', encoding='utf-8')
    output = tmp_path / 'generated'
    main(['-o', str(output), str(source)])
    assert 'stub_only' in (output / '_csv.rst').read_text(encoding='utf-8')


@pytest.fixture
def native_constructor(tmp_path, monkeypatch):
    name = 'diff_native_constructor'
    origin = tmp_path / (name + '.so')
    origin.touch()
    origin.with_suffix('.pyi').write_text(
        'from typing import overload\n'
        'class Widget:\n'
        '    @overload\n'
        '    def __init__(self, value: int): ...\n'
        '    @overload\n'
        '    def __init__(self, value: str, repeat: int): ...\n',
        encoding='utf-8',
    )

    class NativeLoader(importlib.abc.Loader):
        def create_module(self, spec):
            return None

        def exec_module(self, module):
            exec('class Widget:\n    def __init__(self, *args): pass\n', module.__dict__)

        def get_source(self, fullname):
            return None

    spec = importlib.util.spec_from_loader(name, NativeLoader(), origin=str(origin))
    module = importlib.util.module_from_spec(spec)
    module.__file__ = str(origin)
    spec.loader.exec_module(module)
    monkeypatch.setitem(sys.modules, name, module)
    return name


@pytest.mark.sphinx('dummy', testroot='root', confoverrides={
    'extensions': ['sphinx.ext.autodoc'],
})
def test_ClassDocumenter_format_signature_native_overloads(app, native_constructor):
    """Only Patch 1 replaces a native-style constructor signature with stub overloads."""
    state = SimpleNamespace(document=SimpleNamespace(settings=SimpleNamespace(tab_width=8)))
    bridge = DocumenterBridge(app.env, None, Options(), 0, state)
    doc = ClassDocumenter(bridge, native_constructor + '.Widget')
    assert doc.parse_name()
    assert doc.import_object()
    assert doc.format_signature() == '(value: int)\n(value: str, repeat: int)'
