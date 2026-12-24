# Behavioral differences and test plan

Patch 1 adds a source-analysis fallback, not an import fallback: an already loaded module whose file has a non-Python suffix can be analyzed using a sibling `.pyi`. Patch 2 instead changes autodoc imports to execute a sibling stub for a native module and leaves ModuleAnalyzer's native-file rejection unchanged.

* ModuleAnalyzer.get_module_source: register a synthetic loaded native module with an existing sibling stub. Patch 1 should return the stub filename; Patch 2 should reject the native filename.
* ModuleAnalyzer.for_module: the same kind of loaded module with documented attributes should yield attribute documentation only with Patch 1.
* Documenter.generate: an unimported native module with an unusable binary and a valid Python stub can be documented by Patch 2 but cannot be imported by Patch 1.
* autosummary.import_by_name: resolve a function present in the sibling stub of an unimported native module. Patch 2 can resolve it; Patch 1 cannot load the binary.
* _StubFileLoader.get_source: this class exists only in Patch 2 and its name is private. A direct test would violate V1. Its behavior can be exercised indirectly by the public import APIs, but no direct invocation will be used.
* Builder.read: read an automodule directive for an unimported native module with a stub-only docstring. Patch 2 should include that text in the resulting doctree; Patch 1 should not.
* generate_autosummary_docs: process an autosummary entry naming a function only defined in a native module's stub. Patch 2 should write the requested page, whereas Patch 1 cannot resolve the object.
* ClassDocumenter.format_signature: an already loaded native module has a runtime class and a sibling stub declaring overloaded constructors. Patch 1 can analyze those overloads, while Patch 2 cannot analyze the native module source.
* autosummary.generate.main: use the same native/stub import distinction via a real input RST file and verify generated output.

Use separate temporary module names and directories, clean sys.modules through pytest monkeypatch, and avoid modifying any Sphinx code or private state. Candidate outputs will be confirmed by difftest before retaining assertions. The empty binary is deliberately an invalid import fixture; it ensures that successful imports are attributable to stub support, not a platform-specific native extension.

## Observed outcomes

The probes confirmed all nine planned indirect/direct cases. In particular:

* `get_module_source` returns `(stub_path, None)` in Patch 1 and raises `PycodeError` in Patch 2.
* `for_module(...).find_attr_docs()` returns `{('', 'answer'): ['Attribute documentation', '']}` only in Patch 1.
* The runtime constructor signature is `(value)` in Patch 2; Patch 1 returns `(value: int)\n(value: str, *, flag: bool = False)` from the stub overloads.
* Patch 2's module documenter emits `   STUB_MODULE_DOCUMENTATION`, and its builder puts that documentation into the doctree. Patch 1 emits neither.
* Patch 2 resolves the stub function, returns the generated function-page path, and writes the CLI class page. Patch 1 raises an autosummary import exception for these inputs.
* A separate public `import_by_name` call on a stub containing a Latin-1 encoding cookie produces the docstring `café` in Patch 2. This indirectly exercises `_StubFileLoader.get_source` and `decode_source`, without accessing the private class. This test is assigned to both the public import target and the loader target.

Other code-level distinctions not needed for these representative tests include Patch 1's broader filename heuristic (any non-Python suffix and the portion before the first dot) versus Patch 2's recognized native suffixes; these can be exposed with non-native suffixes or dotted basenames. Patch 2 also changes cached-module handling, the reload location and stub-reload exclusion, and ImportError propagation/formatting. Relevant inputs would be an already cached module (including a None entry), `SPHINX_AUTODOC_RELOAD_MODULES` with stub imports, and modules that raise ImportError themselves. Those branches are not asserted by this suite; the selected tests use no reload environment behavior and no deliberately raised module exceptions.
