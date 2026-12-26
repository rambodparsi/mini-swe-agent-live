# Patch comparison

## LinuxMixin.support_package_url

Both patches replace the download URL prefix with exactly the same value:
`https://github.com/astral-sh/python-build-standalone/releases/download/`.
They leave the architecture selection, support revision splitting, filename construction, return value, and exceptions unchanged. The only differences between the patches are docstring wording and wrapping, not URL-generation behavior.

Consequently, no supported input distinguishes their functional behavior. This includes native architectures, 32-bit Python on 64-bit hosts, and the support revision examples in the supplied tests. Documentation-text assertions would not test the requested functional behavior and are not included.

## BuildCommand.__call__

The supplied call trace shows that a support update reaches URL generation through the build, update, support installation, and download operations. Both patches produce the same URL at that point. Neither patch changes any other operation along this path. Therefore neither a build with a support update nor a build without one distinguishes these patches through functional behavior.

## Test disposition

There are no distinguishing behavioral tests for either target. The test file intentionally contains no tests; shared behavior or differences from the unpatched baseline would not distinguish Patch 1 from Patch 2.
