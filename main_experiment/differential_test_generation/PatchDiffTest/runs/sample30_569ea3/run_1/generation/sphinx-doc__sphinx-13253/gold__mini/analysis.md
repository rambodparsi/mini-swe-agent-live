# Behavioral comparison and test plan

Patch 1 changes importing: it substitutes a stub loader for native modules with
sidecar stubs, moves optional reload into import_module, and changes import error
handling. Patch 2 instead keeps runtime importing unchanged, finds native sidecar
sources during analysis, records AST signatures, and uses those signatures when
formatting functions, classes and methods from a .pyi analyzer.

1. ClassDocumenter.format_signature: attach a real analyzed stub containing an
   annotated __init__ to a documenter for a runtime class with a different
   constructor. Patch 2 uses the stub, removes self and suppresses the return.
2. FunctionDocumenter.format_signature: a runtime function with a different
   signature and an ordinary annotated stub reveal Patch 2's stub formatting.
   Overloads alone do not distinguish the patches: both already format them.
3. MethodDocumenter.format_signature: a static runtime method and annotated stub
   reveal stub preference without accidentally dropping the first parameter.
4. ModuleAnalyzer.get_module_source: a loaded native module with an ABI-tagged
   filename and existing sidecar stub is accepted only by Patch 2. A directly
   loaded .pyi filename is another newly accepted input class.
5. Parser.__init__: Patch 2 initializes the public signatures mapping, including
   for empty input; Patch 1 does not expose this mapping.
6. ModuleAnalyzer.find_attr_docs: lazy analysis now publishes signatures as well
   as attribute docs. Analyze source containing both an attribute and function.
7. Parser.parse: Patch 2 collects qualified class method signatures, excluding
   local functions inside functions, independently of overload recording.
8. Documenter.generate: import a module whose loader has native origin and a
   sidecar stub. Patch 1 attempts stub execution; Patch 2 imports the runtime
   object normally. Generated runtime content/error behavior reveals this.
9. autosummary.import_by_name: use the same class of external native-origin
   loader. Stub substitution changes whether runtime members can be imported.
10. _StubFileLoader.get_source: do not access this private class directly. Reach
    the loader via the public module loader protocol after an import attempt,
    then call get_source. Patch 1's loader decodes the sidecar bytes; Patch 2's
    original external loader returns no source. Import failure may leave the
    module registered, so obtain it from the normal module registry.

Tests will use temporary external modules/files and public documenter/parser
interfaces, not replace Sphinx code. Exact assertions and the loader behavior
will be verified with difftest before submission.

## Observed difftest results

The final suite has ten tests, one for each requested target. Nine pass with
Patch 2 and fail with Patch 1; the indirect loader test passes with Patch 1 and
fails with Patch 2. No validity warnings were reported.

* Class formatting: Patch 1 `(runtime)`; Patch 2 `(count: int = 3)`.
* Ordinary function formatting: Patch 1 `(runtime)`; Patch 2
  `(value: int) -> str`. The initial overload-only probe passed on both and was
  replaced rather than retained.
* Static method formatting: Patch 1 `(runtime)`; Patch 2 `(size: int) -> str`.
* Native source lookup: Patch 1 raises PycodeError; Patch 2 returns the sidecar
  filename and None for the source string.
* Empty Parser: only Patch 2 has the empty public signatures mapping.
* Lazy analyzer: only Patch 2 publishes the parsed `scale` signature.
* Parser.parse: only Patch 2 publishes `Widget.run`; local functions are absent.
* Module generation: Patch 2 includes runtime documentation; Patch 1 produces
  the module directive without that documentation.
* Autosummary: Patch 2 imports the runtime answer value 42; Patch 1 raises an
  import exception for the member.
* Loader source: the loader reached through the module registry after the import
  attempt returns decoded Latin-1 stub text with Patch 1 and None with Patch 2.
  This exercises get_source without referencing the private loader class.

The documenter tests use the repository's existing public test setup helper.
Temporary modules and import finders represent external inputs only.
