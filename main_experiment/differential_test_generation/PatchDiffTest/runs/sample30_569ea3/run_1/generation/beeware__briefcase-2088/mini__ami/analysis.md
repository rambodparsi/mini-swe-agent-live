# Patch comparison

The supplied Patch 1 and Patch 2 are identical. Both change the support-package documentation and change the GitHub release owner from `indygreg` to `astral-sh`. Neither changes revision parsing, architecture selection, or filename construction relative to the other.

## LinuxMixin::support_package_url

There is no behavioral difference between the patches. Both construct the same Astral release URL for each supported revision and architecture. Inputs covering native architectures, 32-bit Python architecture mapping, or different revision dates cannot distinguish them. Invalid revisions also encounter identical parsing behavior.

## BuildCommand::__call__

There is no behavioral difference between the patches. The supplied call trace shows that a build with a support-package update reaches `support_package_url` through the update command and support-package download. Since that method has identical implementations in both patches, the build selects the same download URL under either patch. Builds that do not reach this method also have no changed code that could distinguish these patches.

## Test decision

No semantic distinguishing tests exist for these identical changes. The test file intentionally contains no tests; asserting the new owner would distinguish either patch from the base version, not Patch 1 from Patch 2.
