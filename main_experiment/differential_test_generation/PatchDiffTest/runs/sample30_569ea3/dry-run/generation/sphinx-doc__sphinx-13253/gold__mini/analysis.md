# Behavioral differences and proposed inputs

Patch 1 changes importing: uncached native modules with adjacent .pyi files are loaded from the stub, including its executable statements. Source text is decoded by the new stub loader. Patch 2 keeps runtime importing, but discovers adjacent native stubs for static analysis and collects all top-level/class function signatures.

1. ClassDocumenter.format_signature: attach a real analyzer for a .pyi containing a constructor whose parameters differ from the runtime class. Patch 2 formats the stub constructor without self or a return annotation; Patch 1 uses runtime introspection.
2. FunctionDocumenter.format_signature: a .pyi function signature different from the runtime function selects static parameters in Patch 2 and runtime parameters in Patch 1.
3. MethodDocumenter.format_signature: a .pyi instance method with different parameters selects a bound static signature in Patch 2, rather than the runtime signature in Patch 1.
4. ModuleAnalyzer.get_module_source: a registered runtime native module with an ABI-suffixed file and an adjacent .pyi is accepted by Patch 2; Patch 1 rejects its extension. A freshly imported native module can additionally expose Patch 1's loader-provided decoded source.
5. Parser.__init__: Patch 2 initializes the public signatures mapping even before parsing; Patch 1 has no such mapping.
6. ModuleAnalyzer.find_attr_docs: analyzing source with documented attributes and ordinary functions also populates signatures only in Patch 2.
7. Parser.parse: ordinary and class function declarations produce a qualified-name-to-signature mapping only in Patch 2 (as opposed to just overload information).
8. Documenter.generate: import a fresh synthetic native module supplied by an external import finder, with a stub defining a different documented object. Patch 1 documents the stub object while Patch 2 documents the runtime object.
9. autosummary.import_by_name: the same external native-module input with distinct runtime and stub constants reveals which module is imported.
10. _StubFileLoader.get_source: direct access is prohibited by the private-interface rule. Exercise indirectly through ModuleAnalyzer.get_module_source after a public autosummary import; a source encoding cookie in the stub checks decoding through the loader. No private symbol is accessed.

Tests will use real Parser/ModuleAnalyzer objects, real Sphinx documenters and an external import finder for test-owned modules. No project behavior will be replaced. Test outcomes and exact rendered values will be checked with difftest before submission.

## Observed results

The completed difftest run distinguishes both patches on all ten tests:

- Patch 2 renders `(label, /, *, count=2)`, `(stub, /, *, flag=False) -> int`, and `(item, *, enabled=True) -> str`. Patch 1 renders the runtime constructor/function/method parameters instead.
- Patch 2 discovers the adjacent ABI-native stub for an already imported module; Patch 1 raises PycodeError.
- Patch 2 exposes the empty parser signature registry, records the qualified class method but not its nested function, and publishes the analyzer's ordinary function signature after find_attr_docs. Defaults in these parsed signatures preserve source form, so the default is compared via its string representation.
- Patch 1 generates the stub docstring; Patch 2 generates the runtime docstring (despite using the stub signature).
- Patch 1's autosummary import returns the stub's `café` constant; Patch 2 returns `runtime`.
- After that public import, Patch 1's public analyzer API returns the decoded Latin-1 stub text supplied by the loader. Patch 2 returns a discovered stub path with no loader source text. This indirectly covers the private loader without accessing any private name.

The directive bridge uses a real docutils document with tab_width configured, matching the needs of the public documenter interface. External test modules and their finder are scoped to each test; no Sphinx code is mocked or replaced.
