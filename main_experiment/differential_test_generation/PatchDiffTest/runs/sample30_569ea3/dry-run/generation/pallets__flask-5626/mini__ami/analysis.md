# Patch comparison

## Executable changes

Both patches add identical Flask configuration defaults: MAX_FORM_MEMORY_SIZE =
500_000 and MAX_FORM_PARTS = 1_000. Both define the same three request properties,
with identical getter branches and setter assignments:

1. A non-None per-request override wins (including zero).
2. Without a current application, return the corresponding superclass value.
3. Otherwise, return the corresponding application configuration entry.

Both use None as the unset override marker. Thus setting an override to None
restores fallback behavior in either patch rather than independently disabling a
configured limit. Both expose the same setter signatures.

Patch 1 includes property documentation and additional type-checker suppression
comments. Patch 2 places all three backing defaults together, rather than before
each corresponding property. These changes do not affect request processing.
Although property documentation is introspectively different, checking that
would not reveal a semantic difference in either requested function and would
not be an appropriate behavioral test of those functions.

## Target: src/flask/wrappers.py - Request::_load_form_data

Public access to request.form invokes form loading, whose parser obtains the
max_form_memory_size property. Application configuration and per-request
non-None overrides therefore select the same parser limit under both patches.
Small URL-encoded bodies with a smaller configured memory limit, larger
per-request overrides, zero limits, and None fallback overrides cannot distinguish
the patches. Multipart form parsing also gets identical max_form_parts and
max_content_length values. Outside an application context both patches use the
same superclass fallback. No distinguishing supported input was identified.

## Target: src/flask/testing.py - FlaskClient::open

A public test-client request dispatches the application; a route reading
request.get_data() or request.get_json() obtains max_content_length through the
request stream. Both patches select exactly the same limit for every application
configuration, request override, and application-context state. Bodies exceeding
an application limit, bodies accepted after raising the limit per request, zero
limits, and None fallback overrides cannot distinguish the patches. Neither
patch changes FlaskClient.open itself. No distinguishing supported input was
identified.

## Validation plan

Run supplementary public-interface probes through difftest for configured
limits, raised per-request limits, zero limits, and None fallback for both form
parsing and raw body reading. These probes are equivalence checks, not proposed
differentiating tests. If their outcomes match as expected, submit no
non-distinguishing tests and report the absence of a difference for both targets.

## Validation results

`difftest /work/probe_equivalence.py` ran eight public-interface cases (four
memory-limit cases and four content-length cases). All eight passed under both
Patch 1 and Patch 2: configured limit 4 rejected the body, None restored that
configured limit, zero rejected the body, and override 100 accepted and returned
the submitted content. Several cases differed from the base commit, confirming
that the probes exercised the shared patch changes rather than an unrelated
path. No case distinguished the patches.

The tool flagged the intentional public property setter assignments as V2
warnings. These supplementary probes are not submitted as distinguishing tests;
no such tests were found. The submitted test_diff.py therefore contains no test
functions. Executable branch-by-branch equivalence, not probe coverage alone,
is the basis for the no-difference conclusion.
