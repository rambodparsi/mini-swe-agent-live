# Patch comparison

## FunctionResource.read
Patch 1 preserves an explicit ReadResourceContents object and non-string sequences consisting entirely of such objects. Patch 2 retains the original JSON-conversion behavior. Inputs returning a single explicit content item or a tuple of text and binary content items reveal this difference. Ordinary str/bytes returns and delegation to another Resource's read implementation are unchanged.

## FastMCP.read_resource
For ordinary resource text/bytes, Patch 1 returns one ReadResourceContents object; Patch 2 returns a one-element list. A resource registered with the public resource decorator and returning plain text reveals the return-shape difference. Patch 1 also preserves explicit content returned by a custom Resource, whereas Patch 2 wraps it as the content of another item.

## Context.read_resource
This delegates to FastMCP.read_resource, so its behavior inherits those differences. A Context attached through its public constructor to a FastMCP containing a custom Resource returning explicit content reveals whether that item and its MIME type are preserved or nested.

## Server.read_resource
The public decorator installs a request handler. Patch 1 accepts a single ReadResourceContents and converts it into one protocol content item. Patch 2 accepts only an iterable (besides legacy str/bytes), so a single explicit content item is not handled the same way. Valid homogeneous iterables are handled equivalently. Legacy str/bytes also produce different deprecation-warning messages. Patch 1 rejects invalid iterable elements whereas Patch 2 drops them, but such elements are outside the annotated input contract and will not be tested.

## Server.call_tool
Both patches make precisely the same annotation change from Sequence to Iterable. The executable decorator and handler behavior is unchanged. No semantic differential test is available for this target.

## Resource.read
Patch 1 changes only the abstract method's return annotation and documentation; the method body remains pass. There is no runtime behavioral difference to test through this abstract interface. Custom implementations can exercise downstream differences, but cannot demonstrate a difference in the abstract method itself.

## FastMCP.__init__
The constructor and setup path are unchanged. Its call to Server.call_tool reaches the same executable code in both patches. Resource-reading differences occur on later reads, not during construction, so no distinct constructor difference is identified.

# Validation plan
Use synchronous pytest tests driving async public methods with asyncio.run. Invoke low-level registered handlers through the public request_handlers mapping. Inspect constructor signatures if needed, without source inspection. Record observed outcomes with difftest and keep only tests that differentiate the patches.

# Observed validation results

`difftest /work/test_diff.py` confirmed all four final tests pass under Patch 1 and fail under Patch 2, with no validity warnings:

- FunctionResource.read: Patch 1 returns the explicit tuple, including non-UTF-8 binary content. Patch 2 raises ValueError during JSON conversion because the bytes cannot be decoded as UTF-8.
- FastMCP.read_resource: Patch 1 returns ReadResourceContents for plain text; Patch 2 returns a list.
- Context.read_resource: Patch 1 returns the exact explicit item from the custom Resource. Patch 2 returns a list containing an outer ReadResourceContents whose content is that item.
- Server.read_resource: Patch 1 produces one protocol text item with text `hello` and MIME type `text/custom`; Patch 2 raises ValueError for a single ReadResourceContents.

The tests use public constructors, registration methods, read methods, and the low-level server's public request_handlers mapping. They do not inspect source or private state and do not replace project code. The exploratory probe is not part of the submitted test file.
