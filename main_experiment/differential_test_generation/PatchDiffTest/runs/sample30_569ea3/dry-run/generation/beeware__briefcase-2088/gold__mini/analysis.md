# Patch comparison

## Executable changes

Both patches replace the same download URL prefix with:

`https://github.com/astral-sh/python-build-standalone/releases/download/`

Their remaining differences are docstring wording and wrapping: Patch 1 includes “(nee indygreg's)” and reflows/punctuates the system-package explanation. These documentation differences do not change URL generation or build behavior. Testing documentation text would not reveal a semantic difference in either requested operation.

## Targets and revealing inputs

### src/briefcase/platforms/linux/__init__.py - LinuxMixin::support_package_url

Both patches retain identical architecture selection, revision splitting, and URL interpolation. Valid revisions such as `3.10.9+20230116` produce the same URL under both patches for every architecture and bitness combination, including the x86_64-to-i686 and aarch64-to-armv7 conversions. Neither patch changes failure behavior for revision parsing. There is no input revealing a behavioral difference between the patches.

### src/briefcase/commands/build.py - BuildCommand::__call__

The supplied call trace shows that a build with `update_support=True` reaches the URL method through the update command, support-package installation, and support-package download. Both patches provide the same URL at that point. Builds that do not reach the method likewise cannot distinguish the patches, since neither patch changes the build implementation or any other executable code. No supported build input reveals a behavioral difference.

## Test decision

No semantic distinguishing tests can be written for these targets from these patches. In particular, asserting the new URL would distinguish either patch from the base commit, but would not distinguish Patch 1 from Patch 2. The test file therefore intentionally contains no tests; the report records the reason for each uncovered target.
