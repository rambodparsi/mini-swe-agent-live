# Patch comparison

Both patches add the existing enrollment URI to the challenge dictionary. Patch 1
names the field `link`; Patch 2 names it `otpauth`. Neither changes how the URI or
QR image is generated. The HOTP change follows the same pattern but is outside
the specified push-enrollment target.

The public `/validate/check` endpoint runs `policy_wrapper`. After successful
passthrough authentication of a user with no tokens, the
`enroll_via_multichallenge=push` policy causes its postpolicy processing to call
`PushTokenClass.enroll_via_validate`. The returned JSON's
`detail.multi_challenge[0]` exposes the modified challenge dictionary.

Input revealing the difference: an LDAP user with a valid password and no token,
a passthrough authentication policy, an enroll-via-multichallenge push policy,
and an enrollment policy configuring the Firebase gateway and registration URL.
A POST of the username/password to `/validate/check` then produces the enrollment
challenge. Checking the URI under `link` distinguishes Patch 1 from Patch 2.
There is only one independent behavioral difference in this target, so only one
test is needed. No device registration, network request, or cryptographic
analysis is involved.

## Observed validation

`difftest /work/test_diff.py` confirmed that the public response challenge contains
`link` with Patch 1. The same membership assertion fails with Patch 2 (and with
the unpatched base). The test does not compare random enrollment credentials,
transaction identifiers, generated keys, or QR images, so those values cannot
influence its outcome. The LDAP mock prevents external directory access.
