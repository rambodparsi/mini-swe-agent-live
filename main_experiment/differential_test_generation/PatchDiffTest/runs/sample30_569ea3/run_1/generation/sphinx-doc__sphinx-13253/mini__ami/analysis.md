# Patch behavior analysis

Patch 1 only changes source discovery: for any non-Python file suffix it tries a
sibling stub named after the portion of the filename before the first dot.
Patch 2 accepts .pyi source paths directly and restricts native-file fallback to
recognized importlib extension suffixes, removing the entire matching suffix.
Thus a direct .pyi module, an unrecognized native suffix, and a dotted basename
with a recognized suffix expose different source-discovery behavior.

Patch 2 also records ordinary function signatures (not just overloads) during
comment parsing. Parser construction exposes an initially empty `signatures`
mapping; parse fills it with top-level functions and class methods. Local nested
functions are excluded. ModuleAnalyzer.find_attr_docs triggers analysis and
publishes those signatures. These are observable differences even for .py files.

For stub-backed autodoc, Patch 2 uses the analyzer's parsed signatures instead of
runtime introspection. FunctionDocumenter.format_signature can expose annotations
and overloads absent from the runtime object. ClassDocumenter.format_signature
uses __init__ (or __new__), removes the first bound argument and suppresses its
return annotation. MethodDocumenter.format_signature removes the bound receiver,
but not a static method's first argument. These inputs require a real analyzer
whose srcname ends in .pyi, a registered runtime module, and matching qualified
names. Explicit directive signatures bypass this feature.

ClassDocumenter.generate and Documenter.generate discover the module source,
analyze it and then format their respective class/method signatures; synthetic
native modules with adjacent stubs allow exercising that complete pipeline.
Builder.read reaches the function formatter when reading an autofunction
 directive; the parsed document signature can distinguish runtime and stub
parameters. Runtime modules will be registered only as external test inputs,
without replacing any Sphinx implementation.

Planned coverage: direct discovery tests for accepted .pyi paths and rejected
unknown suffixes; parser initialization and parsed qualified signatures; analyzer
signature publication; direct documenter formatting and full generation for
class/function/method stub signatures; a minimal Sphinx build/read for an
 autoloaded function. All assertions will be checked using difftest.

## Observations from difftest probes

Simple .pyi paths work under BOTH patches: Patch 1's fallback finds the same
file. The source-discovery tests instead use (1) a dotted native basename with
two existing candidate stubs (Patch 1 chooses the first-dot basename, Patch 2
the full basename without the ABI suffix), and (2) an unrecognized .native
suffix with an existing adjacent stub (Patch 1 accepts; Patch 2 raises).

Existing overload handling already produces the same function overloads under
both patches. The function tests therefore use a single ordinary stub function.
Observed Patch 2 results include `(x: int) -> str`, constructor fallback
`(token: bytes)` from __new__, static method `(first: int, second: str) -> bool`,
and generated bound method `(item: str) -> bool`. Patch 1 uses runtime
`(*args, **kwargs)` for these inputs. The generated class uses
`(size: int = 5)` under Patch 2. Builder.read with typehints='none' produces
`module.f(x)` rather than `module.f(*args, **kwargs)`.

Parser and analyzer probes confirm that Patch 2 publishes qualified signature
keys f, C.__init__, C.method, C.static and preserves the constructor default 5;
Patch 1 has no signatures attribute. The final tests isolate initialization,
qualified-name parsing, and analyzer publication separately. Runtime module
names are unique per test to avoid analyzer-cache interactions.

## Final verification

All 11 final tests pass under Patch 2 and fail under Patch 1. No validity warnings
were emitted by difftest. The analyzer's default value is Sphinx's preserved
source representation, so its observed repr ('5'), not integer equality, is
asserted. The coverage report lists at least one differentiating test for each
of the ten requested targets.
