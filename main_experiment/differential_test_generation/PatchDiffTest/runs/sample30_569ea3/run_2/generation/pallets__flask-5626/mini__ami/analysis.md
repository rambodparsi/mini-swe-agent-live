# Patch comparison

## Target: src/flask/testing.py - FlaskClient::open

No semantic difference was found in the requested behavior.

`FlaskClient.open` dispatches a request to the application. When a view accesses
`request.form`, Flask delegates form loading to Werkzeug, which reads the
request's `max_form_memory_size` property to configure the form parser.
Neither patch changes `FlaskClient.open` or that delegation.

Both patches add the same configuration defaults: `MAX_FORM_MEMORY_SIZE` is
500,000 and `MAX_FORM_PARTS` is 1,000. Both implement the memory-limit getter
with exactly the same decisions:

1. Return the per-request override when it is not `None` (including zero).
2. Without an active application, return the parent request's limit.
3. Otherwise return the application's `MAX_FORM_MEMORY_SIZE` setting.

Both setters store the supplied value identically. Setting the override to
`None` therefore restores fallback behavior in both patches, rather than
independently disabling a configured limit. Both also implement identical
content-length and part-count limits, so those surrounding parsing constraints
do not introduce an indirect difference.

The actual differences are explanatory property docstrings, placement of
static-type-checker comments, and placement of the three class-level default
attributes. All three defaults are `None` in both patches, and their placement
relative to these property definitions does not change request parsing.
Documentation introspection is not a distinct form-parsing behavior and is not
used as a substitute for a behavioral test.

## Input classes considered

- Default configuration, with form data below, at, or above its limit.
- Explicit integer configuration values, including zero, and `None`.
- Per-request integer overrides and resetting an override to `None`.
- URL-encoded forms and multipart forms, including file parts.
- Parsing subject to content-length or multipart-part-count constraints.
- The parent-property fallback outside an application context (not normally
  reached while dispatching a request through the client).

Each class takes the same branches and supplies the same values to the same
parser under both patches. Consequently no allowed input was identified that
would distinguish the patches through the requested public behavior. No
non-distinguishing tests or documentation-inspection tests are submitted.
