# Patch comparison

Both patches replace the download URL prefix with
`https://github.com/astral-sh/python-build-standalone/releases/download/`.
Their executable changes are identical. The differences between the patches are
only docstring wording and wrapping, not URL construction or control flow.

## LinuxMixin::support_package_url

Both patches preserve architecture selection (including 32-bit Python mappings),
revision splitting, release datestamp selection, and archive filename formatting.
All supported revision and architecture inputs therefore produce the same URL
under both patches. Malformed revisions also encounter unchanged parsing logic.
There is no permitted input that exposes a functional difference. Inspecting the
changed docstring would test documentation rather than the requested behavior.

## BuildCommand::__call__

The supplied call trace reaches support_package_url through the update command's
support-package installation path. Both patches supply the same URL to that path;
neither changes the build command or any intervening code. Builds requesting a
support update therefore have identical patch-dependent behavior. Builds not
requesting that path are likewise unaffected. No distinguishing input was found.

## Test disposition

No distinguishing tests are submitted: asserting the new URL would distinguish
both patches from the base repository, but not Patch 1 from Patch 2. The existing
support-package URL tests are used as a shared-behavior check only.

## Validation limitation

Two attempts to run the repository's existing URL tests with difftest were
blocked by PermissionError writing /difftest/out/run/session.json, including
an attempt after making the output directory writable. No tests were collected,
and no runtime equivalence claim is based on those failed runs. The conclusion
above follows from the identical executable changes in the supplied patches.
