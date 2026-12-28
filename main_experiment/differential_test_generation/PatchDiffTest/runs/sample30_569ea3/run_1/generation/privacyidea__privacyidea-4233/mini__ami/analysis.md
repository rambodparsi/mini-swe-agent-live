# Patch comparison

The supplied push-token changes add the same value, `init_details.get("pushurl", {}).get("value")`, under different keys in the enrollment challenge: Patch 1 uses `otpauth`; Patch 2 uses `link`. The image, client mode, transaction ID and other enrollment behavior are unchanged by the supplied diffs. The HOTP changes have the same naming difference, but the requested target specifically follows the push enrollment path.

The public `/validate/check` endpoint invokes the postpolicy `policy_wrapper`. With successful LDAP passthrough and `enroll_via_multichallenge=push`, the postpolicy enrollment handler calls `PushTokenClass.enroll_via_validate`. Its generated challenge is returned in `detail.multi_challenge`. Thus a valid LDAP user with no token, a configured Firebase gateway, and enrollment policies supplying the registration URL and TTL reveal the URI field-name difference through the public response.

Use one test to check the push enrollment URI representation in the returned challenge. No exact random serial, enrollment credential, image, or timestamp will be asserted. No project code will be replaced. LDAP is an external dependency and will use the repository's LDAP mock. A diagnostic run will establish the actual response before final assertions are selected.

## Observed result

The diagnostic requests returned HTTP 200 and `result.authentication == "CHALLENGE"` under both patches. In Patch 1, the first `detail.multi_challenge` entry contains `otpauth` with a URI beginning `otpauth://pipush/Pushy?`. In Patch 2, that same URI is named `link`, not `otpauth`. The final test checks the observed Patch 1 representation and does not assert generated values. This is one semantic difference, covered by one test; checking the alternate name separately would duplicate it.
