# Patch comparison and test plan

Patch 1 only re-exports ReadResourceContents from the low-level package. It
preserves the existing resource-reading implementation. Patch 2 instead changes
successful FastMCP reads from a single ReadResourceContents object to a list
containing that object, and makes the low-level reader accept iterables of
ReadResourceContents instead of a single object. Import tests are not needed for
the requested targets; use the helper_types import supported by both patches.

## Context.read_resource

Context delegates to its associated FastMCP instance. A Context constructed with
fastmcp=server reading a registered textual resource returns the single contents
object in Patch 1 and a one-element list in Patch 2. Test the list result and
its text and MIME type through this public method.

## FastMCP.read_resource

A successful read of a registered resource (including a resource template)
returns a single object in Patch 1 and a one-element list in Patch 2. A template
with a URI parameter will exercise successful template lookup and the changed
return shape. Missing-resource and resource-exception behavior is unchanged,
so it does not merit a differential test.

## Server.read_resource

This decorator registers a protocol request handler. Invoke the handler through
the server's public request_handlers registry with a ReadResourceRequest.
A callback returning a single ReadResourceContents is supported by Patch 1 and
raises ValueError in Patch 2. A callback returning an iterable of contents is
rejected by Patch 1 but produces a multi-part protocol result in Patch 2. Use
mixed text and binary items in the iterable to observe MIME preservation and
base64 serialization, and use a separate singleton callback to observe removal
of the old accepted return type. Legacy str/bytes callbacks remain accepted;
the warning text changes, but testing it would duplicate coverage of this
changed handler rather than add useful resource behavior coverage.

## Server.call_tool

The supplied changes replace Sequence with Iterable solely in the callback type
annotation. Handler execution and result construction are unchanged. Neither
patch adds runtime validation based on that annotation. No semantic runtime
difference to test for this target.

## FastMCP.__init__ (through Server.call_tool)

Initialization calls handler setup and the tool decorator, whose only change is
the callback annotation. There is no runtime difference along this path. A
resource read via an initialized FastMCP differs because read_resource changed,
not because initialization or tool registration changed; do not claim that as
a separate initialization difference.

Tests will assert only outcomes confirmed by difftest, and use no private APIs,
source inspection, or replacement of project code.

## Observed validation

`difftest /work/test_diff.py` confirmed all four tests distinguish the patches:

- Context list result: Patch 2 passes; Patch 1 fails the list assertion.
- FastMCP template list result: Patch 2 passes; Patch 1 fails the list assertion.
- Low-level singleton: Patch 1 passes, with the asserted text, URI and MIME;
  Patch 2 raises ValueError for the ReadResourceContents return type.
- Low-level multipart iterator: Patch 2 passes, preserving both MIME types,
  order, URI, text, and base64 binary data (`AP8=`); Patch 1 raises ValueError
  for the list_iterator return type.

The base outcomes match Patch 1. No validity warnings were reported. All values
asserted by the submitted tests were observed in the passing patched run.
