# Behavioral analysis

Neither patch is a superset of the other.

* Patch 1 changes only ModuleAnalyzer's filename fallback. If an imported module's
  loader supplies no source and its filename is not .py/.pyw (or bytecode), an
  adjacent stub named from the first dot-separated filename component is accepted.
  Patch 2 leaves this fallback unchanged. A cached native module with a neighboring
  stub therefore distinguishes get_module_source, for_module, and constructor
  overload analysis in ClassDocumenter.format_signature. The latter needs an
  introspectable constructor, as provided by many native/Cython modules; a
  test-owned external loader models that contract without replacing Sphinx code.
* Patch 2 changes autodoc's import_module (also used by autosummary), discovering
  native extension specs and executing an adjacent .pyi instead of the extension.
  Patch 1 continues importing the extension itself. A fresh copy of the standard
  library _csv extension alongside a stub defining a stub-only function reveals
  this through import_by_name, Documenter.generate, Builder.read, autosummary
  generation, and the autosummary CLI. Cached modules bypass this substitution.
* Patch 2 introduces _StubFileLoader.get_source. Its public inherited loader
  interface is exercised indirectly: import a native module through autosummary,
  then ask ModuleAnalyzer.get_module_source for the imported module's source.
  A Latin-1, CRLF stub checks decode_source's coding-cookie and newline behavior.
  No test calls or reads the private loader class.
* Patch 2 also changes ImportError wrapping and optional TYPE_CHECKING reloads.
  In particular it skips reloading stub files, and import_object no longer assumes
  every ImportError has two arguments. Stub imports in the repository's normal
  reload-enabled test environment exercise this path. Additional import failures
  are not needed to distinguish the requested targets.
* The stub filename algorithms differ: Patch 1 splits at the first dot, while
  Patch 2 removes a recognized suffix. Patch 1 also accepts arbitrary non-Python
  extensions whereas Patch 2 only recognizes .pyx and EXTENSION_SUFFIXES. The
  selected real extension fixture uses the common unambiguous naming case.

# Planned observations by target

1. get_module_source: pre-import real native _csv; expect adjacent stub filename
   and None source only with Patch 1. A second case imports through autosummary
   and expects decoded stub source only with Patch 2 (also covers target 4).
2. Documenter.generate: document stub-only function; only Patch 2 emits its
   docstring and function directive.
3. import_by_name: retrieve stub-only function; only Patch 2 succeeds.
4. _StubFileLoader.get_source: indirectly covered as described above, with no
   direct private access.
5. for_module: pre-import native module; only Patch 1 parses stub attribute docs.
6. Builder.read: read an autofunction directive; only Patch 2's doctree contains
   the stub-only documentation.
7. generate_autosummary_docs: real autosummary input naming a stub-only function;
   only Patch 2 writes its function documentation page.
8. ClassDocumenter.format_signature: native-style external module with runtime
   constructor and overloaded stub; only Patch 1 uses the overload signatures
   instead of the runtime catch-all signature.
9. main: autosummary CLI input naming the native module; generated module member
   list contains the stub-only function only with Patch 2.

Tests will assert observed values after differential execution. Fixtures isolate
sys.path/sys.modules and use only test-owned files and external module loaders.

# Observed differential results

The completed suite was run with difftest. All nine tests distinguish the patches.

* Patch 1 only: cached-native source returns `(stub_path, None)`; for_module
  finds `['Stub attribute documentation.', '']`; constructor signature is
  `(value: int)\n(value: str, repeat: int)`. Patch 2 raises PycodeError for the
  first two and returns `(*args)` for the constructor.
* Patch 2 only: the importer resolves `_csv.stub_only`; Documenter.generate
  emits its Latin-1 docstring; Builder.read includes that docstring in the
  index doctree; generate_autosummary_docs writes the function page with
  `.. autofunction:: stub_only`; main includes `stub_only` in the module page.
  Patch 1 does not resolve/document this stub-only function and its CLI module
  page lists native runtime members instead.
* Patch 2's loader-backed get_module_source returns the stub path and precisely
  the decoded, LF-normalized STUB_SOURCE. Patch 1 returns the path with None
  source. This observes the private loader solely through public source lookup.

Initial setup failures were corrected: the root fixture uses index.txt, and
DocumenterBridge requires a state.document.settings.tab_width. The final tests
make assertions on values observed in successful differential runs, and neither
replace nor inspect Sphinx implementation objects.
