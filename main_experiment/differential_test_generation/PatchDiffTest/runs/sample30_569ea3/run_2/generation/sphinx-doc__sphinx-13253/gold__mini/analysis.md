# Behavioral differences and test plan

Patch 1 changes autodoc imports: it selects adjacent native-module stubs for execution, changes ImportError handling, and moves optional TYPE_CHECKING reloads into import_module. Patch 2 leaves runtime imports intact and instead reads adjacent stubs as source and records their signatures for formatting.

1. ClassDocumenter.format_signature: with a real runtime class plus an analyzed .pyi constructor, Patch 2 uses the stub constructor, removes self, and suppresses its return annotation; Patch 1 uses runtime introspection.
2. FunctionDocumenter.format_signature: a runtime callable whose signature differs from an analyzed .pyi function distinguishes stub-driven formatting from runtime formatting.
3. MethodDocumenter.format_signature: an ordinary bound-method signature in an analyzed .pyi differs from the runtime method; Patch 2 removes self from the stub signature.
4. ModuleAnalyzer.get_module_source: a loaded native module with an ABI-tagged filename and adjacent .pyi is accepted by Patch 2 but rejected by Patch 1. A directly loaded .pyi also distinguishes acceptance.
5. Parser.__init__: Patch 2 initializes a public signatures mapping, including for empty input; Patch 1 does not.
6. ModuleAnalyzer.find_attr_docs: analysis also publishes collected function signatures in Patch 2. Source containing a documented attribute and an ordinary function reveals this via public analyzer results.
7. Parser.parse: Patch 2 records ordinary and class-qualified signatures, whereas Patch 1 only records overloads. Use a simple function or class method and inspect public parsed signatures.
8. Documenter.generate: native extension import behavior differs, but can be exercised without compiling an extension using a standard-library extension and an adjacent stub exposed through an external import finder. Patch 1 attempts stub execution; Patch 2 retains the real runtime object and uses stub source only. Another difference is handling a module that raises a plain ImportError (Patch 1 propagates its message differently).
9. autosummary.import_by_name: same native import path as (8). An external import finder that supplies an extension-like origin and a usable runtime loader distinguishes Patch 1's stub loading from Patch 2's normal runtime import.
10. _StubFileLoader.get_source is private and exists only in Patch 1. It cannot be called directly under V1. Coverage must use public importing or source analysis, if a public route invokes it; otherwise report the absence of a permissible direct test.

Tests will use public parser/analyzer state and public documenter methods, with ordinary files and external import infrastructure only. No project code will be replaced or inspected. Observations from difftest will determine the final assertions and any uncovered-target explanations.

## Observed results (diagnostic difftest runs)

- Runtime signatures are `(runtime=0)` in Patch 1; Patch 2 returns `(size: int)`, `(value: int, *, enabled: bool = True) -> str`, and `(text: str, /) -> bool` for the three documenter kinds.
- Empty Parser.signatures is `{}` only in Patch 2. Parsing records `Item.method` with `(self, value: 'int' = 4) -> 'str'`. Attribute-doc analysis records `process` with `(data: 'bytes', /) -> 'int'` while retaining the same attribute docs.
- get_module_source on the external native loader raises PycodeError in Patch 1 and returns `(adjacent_stub_path, None)` in Patch 2.
- autosummary-imported answer returns None in Patch 1 (executed stub) and `'runtime'` in Patch 2 (runtime loader).
- generate emits `runtime documentation` in Patch 2 but not Patch 1. Both patches emit the stub signature in this case, by different mechanisms.
- A public route to the private stub loader exists: import_by_name(module_name) followed by ModuleAnalyzer.get_module_source(module_name). Patch 1 calls the loader's get_source and returns decoded Latin-1 text with normalized newlines; Patch 2 returns the adjacent stub path and None. The final test exercises this route without referencing or instantiating a private class.

All final expected values were observed in diagnostic difftest output. The additional import-error/reload differences are not needed to distinguish the listed targets once the native-stub input is used.
