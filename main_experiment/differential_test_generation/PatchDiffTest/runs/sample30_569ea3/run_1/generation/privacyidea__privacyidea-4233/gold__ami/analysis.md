# Patch behavior and target coverage

The provided patches differ only in the public name of the enrollment URI
field added to an enrollment challenge: Patch 1 uses `link`, whereas Patch 2
uses `otpauth`. Both retrieve the same value from pushurl.value (and, on the
separate HOTP path, googleurl.value). Neither changes URI generation, challenge
creation, or policy selection.

For the requested policy_wrapper -> PushTokenClass.enroll_via_validate path,
a successful password authentication with the passthru policy, a user without
a token, enroll_via_multichallenge=push, and a valid push enrollment configuration
causes the post-policy wrapper to return a push enrollment challenge. The
response's detail.multi_challenge entry exposes the changed field name. A test
checks the field name and absence of the alternative name, not random enrollment
secrets or transaction IDs. This is one semantic difference, so one test suffices.

The HOTP change is the same schema change on another token path; it is not an
additional requested target and will not be duplicated in these tests.

## Observed verification

`difftest /work/test_diff.py` reports that the API-level test passes on Patch 1
and fails on Patch 2 (and on the unpatched base) because `link` is absent.
The successful Patch 1 run also verifies that `otpauth` is absent. No additional
behavioral difference is claimed. All setup uses public APIs and the existing
external LDAP mock; no project implementation is replaced.
