# Patch comparison

## Behavioral conclusion

There is no functional difference between Patch 1 and Patch 2 for either target.
Both replace the download URL prefix with
`https://github.com/astral-sh/python-build-standalone/releases/download/`.
All executable statements, branching, argument handling, and returned values are
otherwise identical. Their sole difference is documentation: Patch 1 adds
“(nee indygreg's)” and reflows and punctuates the system-packages paragraph.
Testing documentation text would inspect implementation metadata rather than
the requested function behavior; no such test is submitted.

## LinuxMixin::support_package_url

Both patches read the same host architecture and Python bitness. Both translate
32-bit Python on aarch64 to armv7 and on x86_64 to i686, leave other architecture
values unchanged, split the revision at `+`, and construct the same URL.
The supplied revisions and architecture/bitness combinations therefore cannot
reveal a difference. Revision splitting failures also remain identical, though
invalid inputs are not needed to establish equivalence.

## BuildCommand::__call__

Neither patch changes this method. For a build with `update_support=True`, the
build operation invokes the update command, which installs the support package,
downloads it, and obtains its URL from LinuxMixin::support_package_url. Because
that URL is identical, both patches request the same support artifact and have
the same downstream behavior given identical dependencies. Builds which do not
reach support-package URL resolution are likewise unaffected. No supported
build input distinguishes the patches.

## Test decision

No differentiating tests are possible within the required public-behavior
constraints. test_diff.py intentionally contains no tests, and each target is
reported with an empty test list and an equivalence explanation. The existing
URL regression tests can cross-check that both patches behave identically;
they expect the old indygreg URL, so matching failures in the two patches would
not imply a difference between those patches.

## Validation attempt

Invoked `difftest` on the repository's existing support-package URL tests.
The harness reported no collected results and a PermissionError writing
`/difftest/out/run/session.json` under all three versions. Thus the attempted
run supplies no runtime confirmation; the equivalence conclusion rests on the
identical executable changes in the supplied patches. No unobserved behavioral
assertions were added.
