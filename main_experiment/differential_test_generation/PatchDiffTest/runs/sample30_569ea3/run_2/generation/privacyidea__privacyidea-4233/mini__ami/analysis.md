# Patch comparison

The patches add the same enrollment URI value under different JSON keys:
Patch 1 uses `otpauth`, while Patch 2 uses `link`. Neither changes the
image, enrollment operation, transaction identifier, or client mode.
The HOTP change is analogous but is not the requested push target.

# Target and public path

The requested `policy_wrapper` runs post-response policy processing for
`/validate/check`. With successful LDAP passthrough authentication and the
`enroll_via_multichallenge=push` policy, that processing invokes
`multichallenge_enroll_via_validate`, which calls
`PushTokenClass.enroll_via_validate`. Its challenge dictionary includes the
changed field and is returned in the response's `detail.multi_challenge`.

A valid revealing input is a POST to `/validate/check` with user `alice`
and password `alicepw`, using the repository's mocked LDAP directory,
LDAP passthrough policy, push multichallenge enrollment policy, and a
Firebase gateway configured from the repository test fixture. No real
network service or smartphone registration is necessary.

One test will distinguish the response schema for this enrollment challenge:
it will check the URI field name through the HTTP JSON response. The URI
contains generated enrollment data, so the test will not compare random
credentials or token serials against fixed values. Both field names encode
the same single semantic difference, so separate presence/absence tests
would be redundant.

# Observations

`difftest` confirmed HTTP 200 and result authentication `CHALLENGE` on all
three versions. The challenge keys on the base version contain neither
URI field. Patch 1 adds `otpauth`, whose value begins `otpauth://pipush/`;
Patch 2 instead adds `link` with that URI prefix. The final test selects
the observed Patch 1 schema and does not assert generated URI contents.
