# Patch comparison

Patch 1 only adds a public re-export of ReadResourceContents. It leaves the
runtime implementation of all five targets unchanged. Patch 2 changes resource
return shapes and the low-level resource adapter, but changes only annotations
in Server.call_tool.

## Targets and revealing inputs

1. Context.read_resource delegates to its FastMCP instance. Construct a Context
   with the public fastmcp constructor argument and read a registered binary
   resource. Patch 1 returns a single ReadResourceContents object; Patch 2
   returns an iterable containing that object. The bytes and MIME type should
   remain unchanged.
2. FastMCP.read_resource reads the registered resource and wraps its content.
   A valid parameterized resource URI reveals a scalar ReadResourceContents
   under Patch 1 versus a one-element list under Patch 2. Unknown-resource and
   resource-exception handling are unchanged, so they are not distinguishing
   cases.
3. Server.call_tool: only the callback annotation changes from Sequence to
   Iterable. No handler body, invocation, conversion, or exception behavior is
   changed. Both patches execute the same runtime implementation. No semantic
   differentiating test is justified for this target.
4. Server.read_resource registers a protocol handler. Invoke the registered
   public request handler with a ReadResourceRequest. A callback returning a
   single ReadResourceContents is accepted under Patch 1 and rejected under
   Patch 2. A callback returning a list/iterator of ReadResourceContents is
   rejected under Patch 1 and converted into multiple protocol contents under
   Patch 2 (including text versus base64 binary conversion and MIME types).
   Patch 2 also filters non-ReadResourceContents iterable items, but deliberately
   invalid item types are not needed as test inputs. Legacy str/bytes returns
   keep their conversion behavior, with only a deprecation warning text change.
5. FastMCP.__init__ registers FastMCP.call_tool via Server.call_tool, but that
   path encounters only the annotation-only change above. Initialization and
   tool execution therefore have no runtime semantic difference on this path.
   Resource behavior is tested through the resource targets, not attributed to
   initialization.

Tests will use public constructors, resource decorators, and the low-level
server's public request_handlers dispatch table. No project code is replaced
or inspected. Assertions will be based on execution observations.
