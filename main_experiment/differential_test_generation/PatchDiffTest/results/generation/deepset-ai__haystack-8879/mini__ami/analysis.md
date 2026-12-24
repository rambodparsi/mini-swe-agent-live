# Behavioral differences and test plan

Both patches group streamed tool-call deltas by index and append argument fragments. Ordinary streams with an ID only in the first delta therefore behave alike.

1. **An ID-bearing delta for an existing index:** Patch 1 replaces the entire accumulated record whenever a delta has a nonempty ID. Patch 2 only updates that record's ID, preserving its name and argument fragments. A complete named call followed by a delta repeating its ID without function data reveals whether the accumulated call survives. This input uses the SDK's optional delta fields and repeated index/ID pattern already present in the supplied repository test.
2. **No ID supplied:** Patch 1 initializes the stored ID to the empty string, while Patch 2 initializes it to `None`. A named call with complete JSON arguments and an omitted ID reveals this distinction in the returned ToolCall.id. The SDK delta ID and the project's ToolCall ID are optional.

Both differences can be observed using the public OpenAIChatGenerator.run interface with a streaming callback. Its documented streaming path calls the private conversion method; no private method needs to be invoked or read. Tests will replace only the external HTTP send operation with a deterministic OpenAI SSE response. The public reply's tool calls expose the conversion outcome. Each test will cover both requested targets, and each will focus on one of the two differences above.

The first execution will be observational, before adding assertions against values actually seen under the patches.

## Observed results

The initial `difftest` probe returned the following public `reply.tool_calls`:

- Repeated ID: Patch 1 returned `[]`; Patch 2 returned `[ToolCall(tool_name='get_weather', arguments={'city': 'London'}, id='call_weather')]`.
- Missing ID: Patch 1 returned the same weather call with `id=''`; Patch 2 returned it with `id=None`.

The final assertions use precisely these Patch 2 observations. Each test exercises both `run` and its streaming conversion path, without accessing project-private methods or replacing project code.
