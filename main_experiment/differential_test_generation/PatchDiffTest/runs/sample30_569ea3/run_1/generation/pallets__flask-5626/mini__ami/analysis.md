# Patch comparison

## Semantic conclusion

Neither requested target has a behavioral difference between these patches.
The changes to app configuration are identical. The three limit properties
have identical getter and setter logic in both patches. Patch 1 adds property
docstrings and places each private class default next to its property; Patch 2
groups those same defaults before the properties. All defaults remain None.
The type-ignore comments differ, but do not affect runtime behavior.
Documentation introspection could distinguish the patches, but that does not
exercise the requested behavior and is not a suitable distinguishing test.

## Request::_load_form_data

Accessing the public request.form interface invokes form loading, which creates
a parser using max_form_memory_size (as well as the other applicable limits).
Both patches select the same value: a non-None per-request override, otherwise
Werkzeug's default outside an application context, otherwise the application
configuration. Assigning None clears an override in both patches. Zero is a
non-None override in both. MAX_FORM_PARTS and its override likewise behave
identically.

Representative inputs are a URL-encoded form below or above the configured
memory limit, and a form above that limit with a larger per-request override.
Multipart forms and part-count limits also cannot distinguish these identical
branches. No permitted input reveals a difference in this target.

## FlaskClient::open

Opening a request dispatches the application. A view that reads request data
reaches max_content_length through Werkzeug's request stream handling. Both
patches use the same non-None per-request override, superclass fallback outside
an app context, and MAX_CONTENT_LENGTH configuration fallback. Neither patch
changes FlaskClient.open itself.

Representative inputs are request bodies below or above MAX_CONTENT_LENGTH,
and bodies above the configured limit with a larger per-request override.
A zero override and resetting an override to None also follow identical logic.
No permitted input reveals a difference in this target.

## Validation plan

Use temporary public-interface probes to observe form parsing and client body
reading under each patch. These are equivalence checks, not distinguishing
regression tests. Do not submit them as distinguishing tests. If the observed
behavior agrees, leave the submitted test file without tests and report that
neither target has a semantic difference.

## Validation results

Temporary probes were run with difftest, then rerun with assertions based on
observed results. In both patches, form and body inputs with limit 100 returned
200 and `payload`; limit 3 returned 413; limit 3 with request override 100
returned 200 and `payload`. All six checks passed under both patches.
The validator flags request limit assignments heuristically as V2, although
these are the public setters expressly added by both patches, not replacement
of implementation code. These temporary probes are not submitted tests.
The final test_diff.py intentionally contains no distinguishing tests.
