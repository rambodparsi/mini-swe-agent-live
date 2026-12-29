# Patch comparison

## Target: src/briefcase/platforms/linux/__init__.py - LinuxMixin::support_package_url

Both supplied patches change the URL prefix from
`https://github.com/indygreg/python-build-standalone/releases/download/`
to
`https://github.com/astral-sh/python-build-standalone/releases/download/`.

The executable statements in the resulting function are identical. Both retain
identical host-architecture selection, the existing 32-bit Python adjustment,
`support_revision.split("+")` unpacking, release-datestamp selection, and archive
filename formatting. The target is itself the changed public method; there is
no differing helper or call path introduced by either patch.

The differences between patches are confined to documentation: Patch 1 includes
"(nee indygreg's)" and reflows/punctuates the system-package paragraph, whereas
Patch 2 does not. These differences do not change URL generation or exception
behavior. Inspecting documentation text would not test the requested functional
behavior.

## Inputs and distinguishability

No supported input reveals a functional difference. Any supported revision and
host configuration follows identical executable statements under both patches,
including configurations exercising the existing architecture adjustment.
Likewise, any revision parsing error would occur identically in both versions;
invalid inputs are not needed or proposed as tests.

Consequently, no distinguishing tests are submitted. The test file deliberately
contains no tests: a shared expected URL would pass with both patches, not
satisfy the requirement that each test distinguish them.

## Validation attempt

Ran `difftest /work/test_diff.py`. It reported no tests collected under the
base commit or either patch, as intended for this empty submission. The harness
also encountered a `PermissionError` writing `/difftest/out/run/session.json`
in all three environments. No runtime equivalence claim is inferred from this
run; the conclusion above follows from the identical executable patch changes.
