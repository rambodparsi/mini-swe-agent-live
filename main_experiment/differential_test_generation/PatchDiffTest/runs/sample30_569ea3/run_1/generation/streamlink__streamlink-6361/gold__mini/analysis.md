# Patch comparison

`main()` handles `--show-matchers NAME` by calling `show_matchers` with the
session, console and requested name. JSON mode selects the JSON renderer;
otherwise the text renderer is used.

Patch 1 materializes `iter_matchers()` as a dictionary and checks membership.
Patch 2 stops at the first matching name, using `None` both for a missing name
and for a matching entry whose matcher value is `None`.

The concrete candidate input is an undecorated `Plugin` subclass registered
through the public `session.plugins.update()` API, followed by
`main()` with `--show-matchers undecorated --json`. Plugin registration and
undecorated subclasses are patterns used in the repository tests. If the
iterator includes this plugin with `None` matchers, Patch 1 renders an empty
JSON array and exits successfully, while Patch 2 reports Plugin not found and
exits with code 1. The JSON and text cases share the same lookup distinction,
so only one will be tested.

Other code-level differences: dictionary construction consumes the entire
iterator and keeps the last duplicate name, while `next` short-circuits and
keeps the first. These only yield further observable differences if supported
plugin registration can produce duplicate names or iteration side effects.
No such input has been established, so no synthetic iterator or project-code
replacement will be used. For ordinary unique names with non-None matcher
collections (including empty collections), both renderers behave identically.
Patch 1 also tolerates None in the renderers directly, but the target is main,
and Patch 2 rejects None before rendering.

## Observations and final conclusion

The candidate above does **not** distinguish the patches. `difftest` observed
both patches exit with code 1 and print exactly:

```json
{
  "error": "Plugin not found"
}
```

The base version instead exits successfully for this candidate. This is a
shared change from the base, not a difference between the two patches.

Additional public-API probes against the unchanged iterator implementation:

* Registering an undecorated Plugin subclass and a Plugin subclass with an
  explicit empty Matchers collection yields neither in `iter_matchers()`.
* Registering a decorated subclass yields its nonempty matcher collection.
* Overriding a built-in name using `plugins.update()` yields one entry with
  the replacement matchers, not duplicate entries.
* Calling public `load_builtin()` after registering a replacement, and calling
  it repeatedly, likewise yields no duplicate names or None matcher values.

Thus the reachable iterator entries observed here are unique names paired
with nonempty matcher collections. Both lookups choose the same collection
for those entries, and both report the same missing-name error otherwise.
Their renderers then have identical observable behavior. Importing the
priority constants from the defining module versus the public re-export
also provides no identified behavioral difference.

The code-level differences require iterator entries or side effects that
were not obtained through supported inputs: None values, duplicate names,
or a later iteration failure after an earlier successful match. Creating
these by replacing the iterator, touching private caches, or instrumenting
project classes would violate the test constraints. No differentiating test
was found; the exploratory test, which passed under both patches after
confirming the actual output, has been removed from the submitted test file.
