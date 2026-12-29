# Behavioral comparison before tests

## FunctionResource.read
Patch 1 adds passthrough for a ReadResourceContents object and for a non-string/bytes Sequence consisting entirely of such objects. Patch 2 leaves JSON conversion in place. A callable returning a single explicit item reveals object passthrough versus JSON conversion. A callable returning an empty tuple reveals the vacuous all-items check: Patch 1 returns the tuple, Patch 2 returns JSON text `[]`. These are distinct input classes (a single item versus an empty sequence).

## Context.read_resource
Context delegates to its supplied FastMCP instance; neither patch otherwise changes that delegation. Registering a function returning multiple explicit items with different MIME types reveals Patch 1 preserving the sequence and per-item metadata, while Patch 2 serializes it and wraps the resulting text as one item. Use the public Context(fastmcp=...) constructor and resource decorator.

## FastMCP.read_resource
For primitive text/bytes content, Patch 1 returns one ReadResourceContents object while Patch 2 returns a singleton list. A registered ordinary text resource reveals this independently of the explicit-item passthrough paths. For explicit items or sequences, Patch 1 passes through the result, whereas Patch 2 unconditionally puts the resource's read result inside a new content object; this is also exercised through Context above.

## Server.read_resource
Patch 1 retains support for a single ReadResourceContents, whereas Patch 2 accepts only primitive str/bytes or an iterable. A handler returning a single binary item should therefore produce a blob result only under Patch 1. Both patches accept iterables of valid items. They also differ on invalid iterable members (raise versus silently omit), but those inputs are outside the declared contract and will not be tested. Legacy primitive returns are supported in both patches with different deprecation-warning guidance; a bytes-returning handler can reveal this difference without invalid input. Invoke the registered public request handler with the public protocol request model.

## Server.call_tool
Both patches make exactly the same annotation change from Sequence to Iterable and have identical executable bodies. No distinguishing test is available for this target.

## Resource.read
Only Patch 1 changes the abstract method's return annotation/docstring. The abstract method body is still pass, and concrete subclasses implement the operation. There is no runtime difference to test on this abstract method. Concrete FunctionResource behavior is covered separately; annotation inspection would not establish resource-reading behavior.

## FastMCP.__init__
The constructor and handler setup are unchanged. Its path through Server.call_tool reaches an identical change in both patches, so construction and tool handling have no distinguishing behavior. Resource-handler registration reaches the differing Server.read_resource implementation, but registration itself is identical; resource execution differences are covered under the reading targets, not attributed to construction.
