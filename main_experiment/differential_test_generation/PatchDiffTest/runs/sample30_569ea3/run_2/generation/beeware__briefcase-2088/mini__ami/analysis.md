# Semantic comparison

## Target: src/briefcase/platforms/linux/__init__.py - LinuxMixin::support_package_url

The two supplied patches are identical. Both change the documentation to refer to Astral and replace the release URL prefix with:

`https://github.com/astral-sh/python-build-standalone/releases/download/`

Both preserve the same architecture selection, support-revision splitting, release datestamp interpolation, and archive filename construction. The method being targeted is itself the method modified; there is no intervening caller or helper change that could cause the identical edits to behave differently.

Consequently, for the same supported architecture and valid support_revision input, both patches produce the same URL. Varying architectures, Python versions, or release datestamps cannot distinguish them. Any other behavior of unchanged code is likewise shared. The documentation changes are identical too.

There is no input class that exposes a semantic difference between Patch 1 and Patch 2. A test checking the new URL could distinguish either patch from the base revision, but not one patch from the other, so no such test is submitted. The test file is intentionally empty of executable tests.
