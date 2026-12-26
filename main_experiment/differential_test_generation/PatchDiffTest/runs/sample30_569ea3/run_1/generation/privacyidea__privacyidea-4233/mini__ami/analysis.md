# Patch behavior analysis

The supplied diffs differ only in the name of a new challenge-response field:
Patch 1 emits `otpauth`, while Patch 2 emits `link`. Both fields contain the
same `pushurl.value` for push enrollment (and `googleurl.value` for HOTP).

The target `policy_wrapper` executes the wrapped validation endpoint and its
postpolicy. After successful password authentication, the
`enroll_via_multichallenge=push` authentication policy causes
`multichallenge_enroll_via_validate` to call
`PushTokenClass.enroll_via_validate`. Its enrollment challenge is included in
the public validation response's `detail.multi_challenge` array. Thus a valid
LDAP user authenticating with the password, with passthrough, push enrollment,
and Firebase configuration policies enabled, exposes the difference.

A test should submit that request through Flask's public test client and check
that the push challenge has `otpauth` (Patch 1) rather than `link` (Patch 2).
There is only one independent behavioral difference for the requested target;
checking the opposite key separately would duplicate it. The HOTP modification
is outside the requested push call path.

Assertions will be finalized only after observing the actual responses with
difftest. Existing public test setup helpers and LDAP-service emulation may be
reused; no project implementation will be replaced or inspected.

## Observed results

The public validation request returned HTTP 200 and a single push enrollment
challenge. Diagnostic difftest runs observed these challenge keys:

- Base: client_mode, image, message, serial, transaction_id, type.
- Patch 1: the base keys plus otpauth.
- Patch 2: the base keys plus link.

Both patched URI values began `otpauth://pipush/Pushy?`. The final test asserts
that this observed URI prefix is available under `otpauth`, passing Patch 1
and failing Patch 2. It does not compare generated serials, transaction IDs,
QR images, or other random enrollment data. The existing test case's public
setup/teardown methods isolate database state, and the LDAP emulator replaces
only the external directory service.
