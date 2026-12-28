# Patch comparison

## Semantic differences

There are no semantic differences between the supplied patches. Both insert exactly the same two dictionary entries at the same locations:

- HOTP enrollment: `"link": init_details.get("googleurl").get("value")`
- Push enrollment: `"link": init_details.get("pushurl", {}).get("value")`

The differences in abbreviated Git object IDs and the contextual text following the hunk headers are patch metadata, not changes to executable Python.

## Target: privacyidea/api/lib/postpolicy.py - policy_wrapper

The supplied call trace shows that `policy_wrapper` dispatches the wrapped request and applies a postpolicy function. For a qualifying enrollment request, `multichallenge_enroll_via_validate` calls `PushTokenClass.enroll_via_validate`. The push enrollment method builds a challenge dictionary, including the newly added `link`, which becomes observable in the API response.

Both patches obtain this link from precisely the same expression. If `pushurl` contains a `value`, both return that same value. If `pushurl` is absent or its dictionary lacks `value`, both expressions yield `None`. If an unexpected value causes the expression to raise, both execute the same expression and therefore have the same behavior. Other enrollment paths and the HOTP modification likewise have identical executable changes.

Consequently no allowed input to `policy_wrapper`, including requests that trigger push enrollment, can reveal a difference caused by these patches. A test of the newly added link might distinguish either patch from the base revision, but cannot distinguish Patch 1 from Patch 2. No distinguishing tests are submitted.
