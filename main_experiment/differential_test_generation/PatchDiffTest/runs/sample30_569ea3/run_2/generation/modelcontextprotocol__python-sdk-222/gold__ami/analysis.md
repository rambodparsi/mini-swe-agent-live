# Patch comparison

Patch 1 adds a public re-export of ReadResourceContents from mcp.server.lowlevel.
It does not change any of the five target implementations. Tests import the
record from its existing helper_types module, available in both patches, so an
import failure cannot masquerade as a target behavior difference.

Patch 2 changes resource return-value handling. The following tests will use
public resource decorators, Context construction, and the low-level server's
public request_handlers dispatch mapping. No project implementation is replaced
or inspected.

## Context.read_resource

Context delegates resource reads to its FastMCP instance. With a registered
text resource and a Context(fastmcp=server), Patch 1 returns the single
ReadResourceContents record, whereas Patch 2 returns a list containing that
record. A text-resource read through Context reveals the propagated shape
change. This needs no active request/session because reading the local resource
only requires the associated FastMCP instance.

## FastMCP.read_resource

The resource manager lookup and resource.read invocation are unchanged. After
a successful read, Patch 1 wraps the payload in a single record; Patch 2 wraps
that record in a list. A registered binary resource with an explicit MIME type
reveals this change while checking that the payload and MIME type survive.
Unknown-resource and read-error paths do not gain different behavior.

## Server.call_tool

The only edit is Sequence -> Iterable in the callback return annotation.
There is no change to registration, callback invocation, result conversion, or
error handling. Annotations do not enforce a runtime callback return type.
Consequently no semantic runtime difference was identified for this target;
there will be no annotation-introspection test pretending to demonstrate one.

## Server.read_resource

The decorator installs a request handler whose result dispatch changes:

* A callback returning one ReadResourceContents is accepted by Patch 1 and
  rejected by Patch 2 (the record is not an iterable). A request with a callback
  returning a single text record distinguishes the loss of single-record
  support.
* A callback returning an iterable of records is rejected by Patch 1 and
  accepted by Patch 2. Use a finite generator with both a text record and a
  binary record, each with its own MIME type. Patch 2 should produce ordered
  protocol contents with binary base64 encoding. This checks iterable support
  and multipart serialization, independently of the single-record case.
* Legacy str/bytes still produce the same protocol payload; only the warning
  now recommends Iterable[ReadResourceContents]. This is not needed as another
  test since the two supported-return-form tests cover the substantive changes.

## FastMCP.__init__ (tool registration path)

The constructor registers FastMCP.call_tool using Server.call_tool. Neither
that registration nor runtime tool execution changes: the only reachable edit
on this path is the callback annotation described above. There is no semantic
runtime difference to test on this specified path. Constructor-driven resource
handler registration ultimately uses the resource changes already covered by
the resource targets, not a distinct constructor/tool behavior.

## Observed validation

`difftest /work/test_diff.py` ran all four tests under the base and both patches,
without validity warnings:

| Test | Patch 1 | Patch 2 |
| --- | --- | --- |
| Context collection result | assertion failure (not a list) | pass |
| FastMCP binary collection | assertion failure (not a list) | pass |
| Low-level single record | pass | ValueError: unexpected ReadResourceContents return type |
| Low-level multipart generator | ValueError: unexpected generator return type | pass |

The successful runs also observed all asserted payloads, MIME types, ordering,
URI values, and base64 encoding. The base outcomes matched Patch 1 for these
resource tests, consistent with Patch 1's export-only change.
