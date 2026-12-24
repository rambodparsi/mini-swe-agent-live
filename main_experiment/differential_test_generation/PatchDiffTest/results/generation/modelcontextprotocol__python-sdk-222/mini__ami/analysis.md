# Behavioral analysis before tests

Patch 1 adds explicit resource-content support throughout resource reading. Patch 2 leaves that behavior unchanged and only re-exports ReadResourceContents from the lowlevel package. Tests will import ReadResourceContents from its existing helper_types module, so they exercise behavior rather than the unrelated export difference.

## Targets and revealing inputs

1. **FunctionResource.read** invokes its callback and then classifies its return value. Patch 1 returns a ReadResourceContents instance unchanged, and also returns a non-string Sequence unchanged when every member is a ReadResourceContents. Patch 2 instead reaches the existing JSON conversion for these objects. A callback returning one explicit content item reveals the single-item difference; a callback returning an empty list reveals the vacuously accepted sequence boundary (empty sequence versus JSON text). Normal strings, bytes, and nonempty sequences containing ordinary JSON values do not distinguish the patches.

2. **Context.read_resource** delegates to FastMCP.read_resource. Its own executable implementation is unchanged, but it exposes the latter's changed result. A registered function returning a tuple of explicit content items should emerge as that tuple in Patch 1, rather than a single wrapper holding JSON text in Patch 2. This checks sequence propagation through the public Context API.

3. **FastMCP.read_resource** obtains a Resource and awaits its read method. Patch 1 wraps only strings/bytes, forwarding explicit items or collections; Patch 2 always wraps the result. Use a custom Resource whose read returns one explicit item with a MIME type different from the resource's declared MIME type, to isolate FastMCP's forwarding from FunctionResource's conversion behavior.

4. **Server.call_tool** changes only its callback return annotation from Sequence to Iterable. No implementation or validation changes are introduced here. The annotation is not runtime enforcement, so no behavioral difference is identified for valid tool calls. Signature introspection is not a semantic tool-call test.

5. **Server.read_resource** installs a public request handler that translates callback values into protocol content. Patch 1 additionally consumes arbitrary iterables, validates each member, and emits multiple protocol entries; Patch 2 rejects iterable returns. A generator yielding text and binary items checks iteration, ordering, MIME types, and base64 conversion. An empty iterable checks a distinct boundary: a successful empty protocol result rather than rejection. The deprecation warning for legacy str/bytes also changes; it can be checked independently with a legacy text return if needed. Invoke registered handlers through public request_handlers, not private server internals.

6. **Resource.read** is abstract and its body remains pass in both patches. Only its return annotation and docstring change. Subclass overrides do not execute this body. There is no semantic difference in this target itself, and an annotation/docstring inspection would not establish changed resource behavior.

7. **FastMCP.__init__** itself is unchanged. It registers tool and resource handlers. The reached Server.call_tool changes only annotations, so constructor behavior and tool setup do not differ. Resource handler behavior after initialization is covered through FastMCP.read_resource and Context.read_resource, not attributed to a change in construction.

## Test strategy

Use async tests with the asyncio anyio backend for deterministic execution. Use only public constructors, resource registration, Context delegation, and lowlevel request_handlers. Do not inspect source or private project state, and do not replace project code. Assertions below will be confirmed with difftest; any unsupported assumptions will be revised from its observed outcomes.

## Observed validation results

Two difftest runs confirmed all six tests pass on Patch 1 and do not pass on Patch 2 (and baseline). The final run uses an actual generator for the nonempty iterable case. No validity warnings were reported.

- Explicit FunctionResource content: Patch 1 returns the identical item; Patch 2 returns JSON text containing its content and MIME fields.
- Empty FunctionResource sequence: Patch 1 returns []; Patch 2 returns the string '[]'.
- Custom FastMCP resource: Patch 1 forwards the explicit binary item with image/png; Patch 2 nests it inside a ReadResourceContents carrying the resource's text/plain MIME type.
- Context tuple: Patch 1 returns the identical tuple; Patch 2 returns one text/plain item containing JSON for both entries.
- Lowlevel generator: Patch 1 returns ordered text and base64 binary protocol entries with the requested URI and explicit MIME types. Patch 2 raises ValueError for the generator return type.
- Lowlevel empty iterator: Patch 1 returns an empty contents list; Patch 2 raises ValueError for the tuple_iterator return type.

The final target report lists the four behaviorally differentiated targets and gives no-runtime-difference explanations for the abstract base read method, call_tool, and constructor.
