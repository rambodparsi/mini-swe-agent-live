# Semantic comparison

## Patch differences

Patch 1 and Patch 2 add exactly the same Python statements at the same locations. Their differences are abbreviated Git object IDs and the descriptive text in unified-diff hunk headers (`def enroll_via_validate` versus `class ...`). Neither difference changes executable code.

Both patches add:

- HOTP enrollment: `"link": init_details.get("googleurl").get("value")`.
- Push enrollment: `"link": init_details.get("pushurl", {}).get("value")`.

## Target relationship

Target: `privacyidea/api/lib/postpolicy.py - policy_wrapper`.

The supplied call trace shows that the wrapper invokes the wrapped endpoint, then its configured postpolicy function. For enrollment during authentication, `multichallenge_enroll_via_validate` calls `PushTokenClass.enroll_via_validate`. The push enrollment method builds a challenge, including the added link field, which is exposed in the authentication response. Neither patch modifies the wrapper or this call relationship.

## Inputs and observable behavior

With valid push enrollment configuration and a generated push URL containing a `value`, both patches place that same value in the challenge's `link` field. If the `pushurl` entry is absent or its mapping lacks `value`, both added expressions return `None`. If an explicitly supplied non-mapping value causes the expression to raise, the expression and exception behavior are identical in both patches. These observations are a comparison of the supplied expressions, not runtime assertions or proposed unsupported inputs.

The HOTP additions are also identical, so selecting HOTP enrollment cannot distinguish the patches either. Requests that never enter enrollment execute unchanged code in both versions.

No input to the target can reveal a semantic difference introduced by these patches. Accordingly, no distinguishing tests are submitted; an empty test file avoids misrepresenting a shared behavior or a base-versus-patch difference as a Patch-1-versus-Patch-2 difference.
