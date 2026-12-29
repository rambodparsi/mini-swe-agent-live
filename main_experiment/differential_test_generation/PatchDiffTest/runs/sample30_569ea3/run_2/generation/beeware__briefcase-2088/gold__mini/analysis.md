# Patch comparison

## Target: src/briefcase/platforms/linux/__init__.py - LinuxMixin::support_package_url

Both supplied patches change the release URL prefix from
`https://github.com/indygreg/python-build-standalone/releases/download/`
to `https://github.com/astral-sh/python-build-standalone/releases/download/`.
Neither changes architecture selection, support-revision splitting, release-date
selection, or archive filename construction. The function itself is the target;
there is no differing helper-function change to propagate to it.

For every supported support_revision and host architecture, the executable
statements are identical, so the returned URL is identical. Architecture-specific
branches cannot distinguish the patches. Exceptions likewise cannot distinguish
them because all executable statements remain identical.

The only difference between the patches is documentation: Patch 1 includes
"(nee indygreg's)" and reflows and punctuates the final paragraph, whereas Patch 2
does not. This does not affect support_package_url's URL-generation behavior.
Testing documentation metadata would not test the requested behavior and would
require inspecting a disallowed double-underscore attribute or source text.

No behavioral distinguishing inputs exist based on these patches. Consequently,
no differential tests are proposed, and the test file intentionally contains no
tests rather than assertions that would pass under both patches.
