# Behavioral comparison and test plan

Patch 2 only re-exports ReadResourceContents from mcp.server.lowlevel. Tests
import that existing class from helper_types, so import availability does not
confound the runtime comparison.

## FunctionResource.read
Patch 1 returns a ReadResourceContents instance unchanged, and also returns
non-string/non-bytes sequences containing only such instances unchanged.
Patch 2 instead routes these values through its existing JSON conversion.
Inputs revealing this are a single content item and an empty sequence (which
satisfies the all-items check and is not the JSON text "[]"). A nonempty tuple
is also exercised through Context below.

## FastMCP.read_resource
Patch 1 wraps only strings and bytes and passes explicit content through.
Patch 2 unconditionally wraps resource output in another ReadResourceContents.
A custom Resource returning a single explicit binary item reveals preservation
of the item and its MIME type versus nesting it in an outer content item.
Using a custom Resource isolates this from FunctionResource's JSON conversion.

## Context.read_resource
Context delegates to FastMCP.read_resource. A resource function returning a
tuple of explicit text and binary items therefore returns that tuple in Patch
1, but a single wrapper around JSON text in Patch 2. This test also covers
FastMCP.read_resource and FunctionResource.read along the delegation path.

## Server.read_resource
The decorator's registered public request handler gains iterable support in
Patch 1. A generator of explicit text and binary items produces ordered wire
contents with MIME types and base64 conversion; Patch 2 rejects it. An empty
iterable produces an empty contents list in Patch 1 and is rejected in Patch
2. Dispatch through the public request_handlers mapping exercises the actual
registered handler without networking or accessing private state.

## Resource.read
Only the abstract return annotation and docstring change. The abstract method
body is still pass, and subclass implementations determine runtime content.
No runtime semantic difference was found in this method itself. The custom
subclass test exercises the newly documented content shape through FastMCP,
not an allegedly changed abstract implementation.

## Server.call_tool
Only its callback return annotation changes from Sequence to Iterable. No
runtime validation, conversion, invocation, or registration behavior changes.
No behavioral differentiating test is justified for this target.

## FastMCP.__init__
Its code is unchanged. It reaches Server.call_tool during handler registration,
but that method's change is annotation-only. Constructing a server with valid
settings does not expose a behavioral difference. Tests instantiate FastMCP
as setup, but do not attribute resource-read differences to its constructor.

## Observed verification

`difftest /work/test_diff.py` reports six passing tests on Patch 1 and six
non-passing tests on Patch 2 (also non-passing on the base). No validity warnings
were emitted. Probes before the assertions established these outcomes:

- The non-UTF-8 explicit binary FunctionResource item is preserved in Patch 1;
  Patch 2 raises ValueError during JSON serialization's UTF-8 decoding.
- The empty FunctionResource result is [] in Patch 1 and the string '[]' in
  Patch 2.
- Context returns the original tuple by identity in Patch 1. Patch 2 returns
  ReadResourceContents containing JSON text.
- A custom resource's explicit item is preserved by identity in Patch 1;
  Patch 2 nests it in ReadResourceContents with the resource's text/plain MIME.
- The low-level generator yields ordered text/custom text and
  application/octet-stream base64 ('AP8=') contents in Patch 1. Patch 2 raises
  ValueError for the generator return type.
- The low-level empty tuple yields an empty contents list in Patch 1 and
  raises ValueError for the tuple return type in Patch 2.
