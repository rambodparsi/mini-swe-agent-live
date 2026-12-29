# Patch comparison

## Target: src/flask/testing.py - FlaskClient::open

There is no semantic difference in request handling between the supplied patches.
The additions to Flask's default configuration are identical. The executable
statements in all three Request limit properties and their setters are also
identical; Patch 1 adds property docstrings absent from Patch 2, plus formatting
and a type-checking comment. These do not change form parsing or client behavior.

## Public-interface relationship

FlaskClient.open dispatches the request through the application. A view accessing
request.form triggers form parsing, which reads Request.max_form_memory_size.
Both patches select that limit in exactly the same order:

1. Return a non-None per-request override if one is set.
2. Outside an application context, use the superclass limit.
3. Otherwise, return the application's MAX_FORM_MEMORY_SIZE configuration.

Both setters store the supplied value identically. In particular, setting None
falls back to the configuration rather than disabling an existing configured
limit in either patch. The other request limits have matching executable logic
as well, so their interaction with parsing creates no difference.

## Input classes considered

- Ordinary URL-encoded and multipart POST bodies with default configuration.
- Form bodies below, at, and above a configured finite memory limit.
- Application memory limits set to None or zero.
- Per-request finite overrides, zero overrides, and resetting an override to None
  before accessing request.form.
- Requests that do not access form data, and requests affected by content-length
  or multipart-part limits.

Every class follows identical branches and supplies identical limits to the same
parser. No input to FlaskClient.open reveals a request-handling difference.
Inspecting documentation would not test the requested parsing behavior and is
not used as a substitute. Therefore no distinguishing behavioral tests are
submitted.
