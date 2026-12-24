# Behavioral analysis before tests

Patch 1 changes only source discovery. For any non-.py/.pyw (and non-bytecode)
path it tries a sibling whose name is the portion before the first dot plus
`.pyi`. Patch 2 accepts `.pyi` paths directly, but only discovers sibling stubs
for recognized importlib extension suffixes, stripping the entire recognized
suffix rather than splitting at the first dot. Thus dotted direct .pyi filenames (where Patch 1 shortens the basename) favor
Patch 2, while an arbitrary `.native` path with a matching stub favors Patch 1.
A dotted extension basename can also select different stub files.

Patch 2 adds a public `signatures` dictionary to Parser at construction,
populates it during parse_comments (reached by parse), and copies it onto
ModuleAnalyzer during analyze (reached by find_attr_docs). Non-overloaded module
functions and class methods are collected; nested function definitions are not.
Patch 1 still collects overloads, but does not expose ordinary signatures in
these dictionaries. Empty parser construction, parsing a function and a class,
and analyzing commented attributes alongside functions reveal separate stages.

For an analyzer whose srcname ends in .pyi, Patch 2's ClassDocumenter,
FunctionDocumenter and MethodDocumenter format_signature methods consume stub
signatures, unless explicit arguments were supplied. Classes prefer __init__
then __new__, and suppress return annotations; bound methods remove their first
parameter, static methods do not. Overloads, typehint configuration and the
signature event are honored. Patch 1 instead retains runtime introspection.
Use runtime objects with deliberately different, valid stub parameter names
and types, with an actual sibling stub and a synthetic native-module path.
This is a source representation difference, not a mocked project function.

ClassDocumenter.generate imports and analyzes the module before reaching
ClassDocumenter.format_signature. A stub-only constructor parameter should
therefore appear in the generated directive only with Patch 2. The inherited
Documenter.generate path for methods likewise reveals stub method parameters.
Builder.read invokes autodoc while parsing a document containing an
autofunction directive; the resulting doctree should contain the stub function
parameter under Patch 2, and the runtime parameter under Patch 1. Tests will
exercise these entry points explicitly, not substitute their implementation.

All tests use public methods and public data attributes. Synthetic module
objects, source files and stubs are test inputs. Expected output will be
confirmed by difftest and revised if necessary.

## First empirical run and refinement

Difftest confirmed the parser/analyzer additions and constructor/static/bound
method differences. Existing overload handling already uses stub overloads
with Patch 1, so the function case must use a non-overloaded stub function.
A simple direct .pyi filename works with both patches because Patch 1
rediscovers the file itself; the direct-path case therefore uses a dotted
basename. Builder.read will check parameter nodes for an ordinary function
with autodoc_typehints=none, rather than an assumed Unicode return arrow.
