# Behavioral comparison and test plan

Patch 1 changes only ModuleAnalyzer.get_module_source. After importing a module,
if its filename has a non-Python suffix it looks for the first filename component
plus `.pyi`. A cached module whose file is `sample.so` and which has an adjacent
`sample.pyi` can consequently be analyzed. It does not make an otherwise
unimportable extension importable. Patch 2 leaves that analyzer behavior unchanged.

Patch 2 changes the autodoc importer. For an uncached native-module spec it looks
for an adjacent stub and executes that stub with a new loader instead of importing
the extension. Thus an empty extension-file fixture (an import failure without
stub substitution) plus a valid executable stub distinguishes the patches through
public autodoc/autosummary operations. Already cached modules bypass substitution.
The loader decodes Python source (including encoding cookies and newline handling).
It can be reached without accessing its private class, by importing such a fixture.

Additional differences in Patch 2 include moving optional TYPE_CHECKING reloads
inside import_module, skipping reloads of stubs, passing ordinary ImportErrors
through instead of wrapping them, and changing import_object's error formatting.
For native specs without a stub, its non-None candidate path can also select manual
module execution rather than importlib's usual loading path. No test will depend
on frozenset suffix iteration order: fixtures use the unambiguous short `.so`
suffix, not an ABI-tagged filename. Tests isolate module names and module caches.

## Target relationships and revealing inputs

1. ModuleAnalyzer.get_module_source: cached synthetic native module and existing
   adjacent stub. Patch 1 returns the stub filename, whereas Patch 2 raises
   PycodeError. Observe the returned source location.
2. Documenter.generate: ModuleDocumenter imports via import_object, then analyzes
   and emits documentation. An uncached native fixture with a stub module
   docstring is documentable only with Patch 2.
3. import_by_name: directly reaches import_module. Import a function defined only
   in the stub of an uncached native fixture and observe its signature.
4. _StubFileLoader.get_source: no direct private access is permitted. Exercise it
   indirectly with import_by_name and a Latin-1 stub with CRLF newlines; observe
   the decoded object's docstring. Patch 1 cannot import the native fixture.
5. ModuleAnalyzer.for_module: delegates source lookup and builds an analyzer.
   A cached native module's adjacent stub contains attribute documentation;
   Patch 1 can extract it, Patch 2 cannot obtain an analyzer.
6. Builder.read: an autoclass directive triggers Documenter.generate/import_object.
   Read an index documenting a class available only in a native fixture's stub;
   inspect the resulting public doctree for the class documentation.
7. generate_autosummary_docs: scans real autosummary input and imports each entry.
   An uncached native fixture with a stub function produces an output RST file
   with Patch 2; Patch 1 fails to import the entry and generates no such file.
8. ClassDocumenter.format_signature: overload lookup calls ModuleAnalyzer.for_module.
   Supply a cached module with a runtime class and adjacent stub containing two
   constructor overloads. Patch 1 can show those overloads; Patch 2 falls back to
   the single runtime signature.
9. autosummary.generate.main: CLI wrapper calls generate_autosummary_docs. Supply
   an input listing a class available only in a native fixture's stub and inspect
   its generated autoclass page.

All assertions will be retained only after observing them in difftest. The native
fixtures are filesystem/module inputs, not replacements of Sphinx code. The
private loader is covered indirectly rather than accessed by name.

## Observed difftest results

The final run distinguishes all nine targets. `test_get_module_source_native_stub_path`,
`test_for_module_native_attribute_docs`, and
`test_ClassDocumenter_format_signature_native_overloads` pass on Patch 1 and fail
on Patch 2. The remaining six tests pass on Patch 2 and fail on Patch 1.
The observed Patch 1 constructor signatures are `(value: int)` and
`(value: str, repeat: int = 1)`, separated by a newline; Patch 2 emits `(value)`.
The encoding test observes exactly `café\nsecond line` through the imported
function's public docstring. No private project interface is accessed, including
in the loader test. An initial documenter fixture lacked docutils state; providing
an ordinary document and state fixed that setup before retaining the tests.
