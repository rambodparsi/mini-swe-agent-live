# Patch comparison

The supplied patches have no semantic difference. Their executable edits are identical; only abbreviated Git object IDs and the descriptive text in the hunk headers differ. Those headers are not Python code.

## Target: privacyidea/api/lib/postpolicy.py - policy_wrapper

The supplied call trace shows that policy_wrapper invokes the wrapped request handler and then its postpolicy function. The multichallenge_enroll_via_validate postpolicy can in turn call PushTokenClass.enroll_via_validate. Neither patch modifies policy_wrapper or that routing.

Both patches add exactly the same challenge field in PushTokenClass.enroll_via_validate:

    "link": init_details.get("pushurl", {}).get("value"),

Consequently, a push enrollment with a pushurl value exposes the same link in both versions. A missing value or absent pushurl yields the same None in both versions. If pushurl has an invalid shape, both versions perform the same operations and have the same exception behavior; such invalid inputs are not needed or proposed as tests.

Both patches also add the identical googleurl link lookup in HotpTokenClass.enroll_via_validate. That change cannot distinguish the patches, including if another enrollment route reaches HOTP instead of push.

## Distinguishing inputs and tests

There are no behavioral differences and therefore no inputs to policy_wrapper that reveal a difference between these patches. Testing link presence could distinguish the unpatched base from both patches, but would not distinguish Patch 1 from Patch 2. No purported differentiating tests are supplied, because such assertions would misrepresent the identical changes. The empty test file is run with difftest to record collection without inventing a behavioral assertion.
