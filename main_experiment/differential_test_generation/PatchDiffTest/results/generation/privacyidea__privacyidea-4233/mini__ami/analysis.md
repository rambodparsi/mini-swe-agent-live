# Patch comparison

The supplied patches store the same enrollment URI under different dictionary
keys. Patch 1 adds `otpauth`; Patch 2 adds `link`. The push challenge otherwise
has the same image, transaction identifier, serial, type and poll client mode.
Neither patch changes the conditions for enrolling a token.

The supplied call trace shows that dispatching `/validate/check` invokes
`policy_wrapper`, whose post-policy function
`multichallenge_enroll_via_validate` calls
`PushTokenClass.enroll_via_validate`. Consequently the public JSON response's
`detail.multi_challenge` entries expose this key-name difference.

Revealing input: a user without a token, valid directory credentials, an auth
policy enabling push enrollment via multichallenge, and a configured Firebase
push enrollment policy. A successful directory authentication followed by
policy-driven enrollment should produce a push challenge containing the URI
under `otpauth` in Patch 1 and `link` in Patch 2. The test will exercise the
HTTP API and assert the observed response-key behavior, not call or replace
project internals. One test suffices because key naming is the only independent
semantic difference for this target; image generation and other challenge
fields are unchanged. The HOTP change is analogous but is not the requested
push enrollment path.

# Observed test result

`difftest /work/test_diff.py` ran the single API test under all three versions.
It passed with Patch 1 and failed with Patch 2 (and the unpatched base) at the
assertion that the push challenge contains `otpauth`. Under Patch 1 the observed
response was HTTP 200 with authentication `CHALLENGE`, challenge type `push`,
`otpauth` present and `link` absent. No validity warnings were reported. The
fixture uses the repository's LDAP service mock and local Firebase test config;
it does not contact an external service or assert random URI components.
