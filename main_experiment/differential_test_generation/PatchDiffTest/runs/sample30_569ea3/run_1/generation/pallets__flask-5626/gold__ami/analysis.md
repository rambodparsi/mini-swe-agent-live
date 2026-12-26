# Patch comparison

## Differences

The supplied patches add the same configuration defaults and the same executable
property getters and setters. Patch 1 additionally supplies documentation strings
for `max_content_length`, `max_form_memory_size`, and `max_form_parts`; Patch 2
omits those strings. Blank lines also differ. These differences do not change
request parsing or client dispatch behavior. Inspecting documentation metadata
would not distinguish the requested functional behaviors.

For each of the three properties, both patches use the same precedence:

1. Return a per-request override if it is not `None` (including zero).
2. Outside an application context, return the corresponding superclass value.
3. Otherwise, return the corresponding application configuration value.

Both setters store the supplied value in the same backing attribute. Setting
`None` therefore restores fallback behavior in both patches, rather than
unconditionally disabling a configured limit. Both patches add defaults of
500,000 for `MAX_FORM_MEMORY_SIZE` and 1,000 for `MAX_FORM_PARTS`.

## Target: src/flask/wrappers.py - Request::_load_form_data

Accessing the public `request.form` interface triggers `_load_form_data`, which
uses Werkzeug form parsing. Parser construction reaches the request limit
properties, including `max_form_memory_size`. Both patches provide exactly the
same values to that parser for the same application configuration, request
overrides, and application-context state.

Relevant input classes include URL-encoded and multipart bodies, fields below,
at, or above a configured memory limit, zero or absent limits, and explicit
per-request limits or resets to `None`. None reveals a difference: the parsers,
limits, returned form data, and limit exceptions are identical between patches.
There is consequently no differentiating test for this target.

## Target: src/flask/testing.py - FlaskClient::open

The public client `open` method dispatches requests through the application. A
view reading `request.get_data()` or `request.get_json()` reaches request stream
handling and `max_content_length`. Both patches return the same content limit
and perform the same dispatch and stream handling.

Relevant input classes include bodies below, at, or above a configured content
limit, unlimited configuration, a zero limit, and per-request overrides or
resets to `None`. Requests without a content length also have identical stream
handling because both patches supply identical limits to the unchanged
underlying implementation. None reveals a difference, so there is no
differentiating test for this target either.

## Test submission

No behavioral assertions are submitted: assertions about shared behavior would
pass on both patches, and documentation inspection would not test the requested
semantics. The test file is intentionally empty apart from its module docstring.
