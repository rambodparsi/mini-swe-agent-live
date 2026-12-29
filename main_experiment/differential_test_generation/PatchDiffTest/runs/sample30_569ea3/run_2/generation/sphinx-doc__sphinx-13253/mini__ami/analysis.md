# Behavioral differences and planned probes

Patch 1 changes source discovery only. For every non-.py/.pyw path it looks
for `<first-dot-separated-basename>.pyi`. Patch 2 accepts .pyi paths directly
and strips a recognized importlib extension suffix to find a neighboring
stub; other file suffixes remain errors. Non-extension .data paths with a neighboring stub and dotted native module
basenames distinguish the source-discovery policies. A simple direct .pyi
path does not distinguish them: Patch 1 rediscovers the same stub path.

Patch 2 additionally initializes a public `signatures` mapping on Parser,
collects ordinary (including asynchronous) function and method signatures,
and copies that mapping through ModuleAnalyzer.analyze. Patch 1 has no such
mapping. Parser construction can reveal the initial empty mapping; parsing
can reveal qualified names and exclusion of nested functions;
find_attr_docs triggers analysis and makes the collected signatures available
alongside attribute documentation.

For stub analyzers, Patch 2's class/function/method format_signature methods
prefer parsed signatures (and overloads) to runtime introspection. Patch 1
only uses the newly discoverable stub for preexisting analyzer purposes.
Inputs will use temporary native-shaped modules with intentionally different
runtime and stub signatures:

* ClassDocumenter.format_signature: typed __init__, with self and return
  annotation omitted in the class signature.
* FunctionDocumenter.format_signature: ordinary typed standalone function.
  Overloads are deliberately not used: both patches already render them.
* MethodDocumenter.format_signature: typed instance method, with self removed.
* ClassDocumenter.generate: a class with only a stub __new__ constructor.
* Builder.read: an autofunction directive for an ordinary typed function,
  configured to suppress type hints, revealing stub parameter names/defaults
  in the resulting doctree.
* Documenter.generate (method documenter): a static method, retaining its
  first argument rather than binding it.

These higher-level entry points obtain analyzers during generation and then
call the modified formatters; direct formatter probes explicitly attach an
analyzed stub through their public analyzer attribute. No private project
state or project implementation replacement is needed. All expected outputs
will be checked with difftest and adjusted to observed results.

## Observed validation

The initial difftest established that simple .pyi paths and overloaded
function signatures do not differ. Those probes were removed/replaced.
The existing make_directive_bridge test helper supplies the directive state
required by runtime formatting, avoiding unrelated setup failures.

The revised difftest confirmed all 11 retained tests distinguish the patches:
Patch 1 formats runtime parameters where Patch 2 formats stub parameters;
Patch 1 lacks the public signatures mappings; Patch 1 rejects dotted native
stub discovery supported by Patch 2. Conversely Patch 1 accepts the .data
neighboring stub rejected by Patch 2. Every asserted output has been observed
under the corresponding patch. Temporary module names are per-test to avoid
ModuleAnalyzer cache sharing.
