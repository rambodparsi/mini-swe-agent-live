# Patch comparison

The patches change the name, not the source or computation, of the enrollment
URL in the challenge response. Patch 1 uses `link`; Patch 2 uses `otpauth`.
The HOTP change follows the same pattern, but the requested target is the
post-policy wrapper reaching PushTokenClass.enroll_via_validate.

## Target: privacyidea/api/lib/postpolicy.py - policy_wrapper

The validation endpoint invokes post-policy wrappers. After a successful
password passthrough authentication, the enroll_via_multichallenge=push policy
causes multichallenge_enroll_via_validate to call the push enrollment method.
That method obtains the push URL from get_init_detail, adds the newly named
field to the challenge, stores the challenge in detail.multi_challenge, and
copies its fields into detail. The wrapper returns this modified API response.

Revealing input: POST /validate/check with the existing LDAP fixture's alice /
alicepw credentials, a passthru authentication policy, a push multichallenge
enrollment policy, and enrollment policies selecting a configured Firebase
gateway and registration URL. No smartphone enrollment completion or external
network call is needed. The returned detail and first multi_challenge entry
have `link` under Patch 1 and `otpauth` under Patch 2. A single test checks this
one schema difference at both public response locations. It does not assert
random enrollment credentials, serial numbers, transaction IDs, or timestamps.

## Observed validation

`difftest /work/test_diff.py` reports the single test passing under Patch 1
and failing under Patch 2 (and the base). The Patch 2 failure is the missing
`link` field in the returned challenge. All assertions, including the nonempty
string URL and its equal copy at detail.link, passed under Patch 1. No validity
warnings were reported.
