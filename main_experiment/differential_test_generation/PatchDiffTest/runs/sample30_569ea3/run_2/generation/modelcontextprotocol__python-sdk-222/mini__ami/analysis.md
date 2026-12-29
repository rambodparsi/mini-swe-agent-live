# Patch comparison and test plan

Patch 2 only adds a public re-export of ReadResourceContents from
mcp.server.lowlevel. The tests import its original helper_types location, which
exists in both patches. The export does not change any target's execution.

Patch 1 changes these runtime paths:

1. FunctionResource.read recognizes a ReadResourceContents return value and
   preserves it instead of serializing it. It also preserves non-string/bytes
   sequences consisting entirely of ReadResourceContents. The empty sequence
   satisfies that check. Inputs: a function returning one explicit content item,
   and a function returning an empty list (the latter formerly becomes JSON).
2. FastMCP.read_resource wraps only str/bytes in a default content item and
   otherwise preserves the resource's result. Previously it always wrapped the
   result, including explicit items supplied by custom Resource implementations.
   Input: a registered custom Resource returning a ReadResourceContents with its
   own MIME type; check identity rather than an extra enclosing content item.
3. Context.read_resource delegates to FastMCP.read_resource. Its body does not
   change, but it exposes the preceding changes, including FunctionResource's
   explicit-sequence handling. Input: a resource template returning a tuple of
   text and binary content items, accessed through Context's public constructor
   and read_resource method. Patch 1 preserves the tuple and item MIME types;
   Patch 2 serializes the tuple before wrapping it.
4. Low-level Server.read_resource's registered handler accepts iterable content
   results and converts each to protocol content, preserving order and MIME
   type. Previously only raw str/bytes or one ReadResourceContents were accepted.
   Inputs: a one-shot generator of text and binary items, and an empty iterable
   (a successful response with zero contents instead of rejection). A separate
   legacy raw-text input exposes the changed DeprecationWarning message, which
   now recommends an iterable rather than one content item. Invoke the handler
   through the public request_handlers registry with a protocol request.

Targets without a runtime semantic difference:

- Resource.read: only its return annotation and docstring change. It remains an
  abstract async method with the same empty body. Implementations determine the
  result; testing a new implementation would not distinguish this method itself.
- Server.call_tool: Sequence becomes Iterable in a nested callback annotation;
  no execution or validation logic changes. Both patches use the same protocol
  result model. Generator callbacks therefore do not distinguish the patches.
- FastMCP.__init__: unchanged. It registers call_tool, but that decorator's only
  change is its annotation, so construction/registration has no changed runtime
  behavior. Resource-reading changes are covered at their actual public targets,
  not attributed to the constructor merely because an instance is necessary.

Assertions in the accompanying tests will be validated using difftest. No
source inspection, private access, monkeypatching, or annotation assertions are
needed. Each test isolates a distinct content shape or warning behavior.

## Observed validation

The final difftest run reports seven tests passing under Patch 1 and failing
under Patch 2, with no validity warnings. Patch 2 serializes the explicit item
and empty list to JSON, serializes and wraps the template's tuple, double-wraps
the custom Resource's item, rejects generator/list low-level results with
ValueError, and emits the older single-item deprecation recommendation.
Patch 1 preserves the asserted object identities, produces the asserted ordered
protocol content (including base64 binary content), accepts zero contents, and
emits the asserted iterable recommendation. The Context test uses UTF-8-safe
bytes to isolate preservation from JSON encoding failures.
