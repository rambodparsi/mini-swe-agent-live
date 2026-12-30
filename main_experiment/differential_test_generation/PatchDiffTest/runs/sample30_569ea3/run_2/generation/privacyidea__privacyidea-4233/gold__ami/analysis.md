# Patch comparison

## Target and call relationship

The target is `privacyidea/api/lib/postpolicy.py - policy_wrapper`.
The supplied trace shows `/validate/check` invoking the policy wrapper, which
runs `multichallenge_enroll_via_validate` as a postpolicy. For a successfully
password-authenticated user with no token and an
`enroll_via_multichallenge=push` policy, that postpolicy calls
`PushTokenClass.enroll_via_validate`. The enrollment method constructs a push
challenge that is exposed in the public JSON response's
`detail.multi_challenge` list.

## Semantic difference

Both patches extract the same `value` from the push enrollment details'
`pushurl` dictionary. Patch 1 publishes that value under `link`; Patch 2
publishes it under `otpauth`. The other challenge fields shown in the patches
are unchanged. Thus the difference is a response-schema difference, not a
change in enrollment URI generation or authentication success.

The HOTP edits make the analogous change, but are outside this target's stated
push call path. No separate HOTP test is needed.

## Revealing input and test plan

Use the existing LDAP fixture's `alice` / `alicepw` credentials, set a default
LDAP realm, enable password passthrough and push enrollment via multichallenge,
and configure the Firebase gateway and push enrollment policies as in the
supplied API test. POST those credentials to `/validate/check`.

One test will inspect the enrollment URI field in the resulting push challenge
through the public endpoint. It will favor Patch 1's `link` schema and reject
Patch 2's `otpauth` schema. Its final assertions will be selected after observing
both actual responses with `difftest`. Dynamic enrollment identifiers and
credentials will not be compared to fixed values. The test will not complete
mobile registration or contact Firebase. Only the external LDAP dependency is
mocked, using the repository's existing fixture.

## Observed results

The diagnostic run returned HTTP 200 and `result.authentication=CHALLENGE`
under all three versions. Patch 1's first challenge included `link` with a
value starting `otpauth://pipush/Pushy?`; Patch 2 exposed that URI as `otpauth`.
The final test asserts the observed Patch 1 field and URI prefix, without
comparing the random serial, transaction ID, or enrollment credential.
