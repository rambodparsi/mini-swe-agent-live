# Behavioral comparison

## show_matchers
Patch 1 consumes all of `session.plugins.iter_matchers()` into a dictionary;
Patch 2 stops at the first matching name and treats a None value as missing.
With duplicate names, the patches would select the last versus first value.
With a None value, Patch 1 would print empty output and Patch 2 would raise.
With an iterator that fails after yielding the requested entry, only Patch 1
would encounter that failure.

These are conditional differences, not established valid test inputs. The public
Streamlink plugin registry exposes unique names; registering an override replaces
its matcher entry. Public registration of an undecorated Plugin class yields no
matcher entry at all, not a None entry. The normal registry uses actual Matchers
collections, not user-supplied iterators. Manufacturing these differences would
require replacing project behavior/state or supplying unsupported inputs.
The imports of the priority constants refer to the same exported constants.

## show_matchers_text and show_matchers_json
Both patches accept Matchers, not a Plugin class. Patch 1 iterates `matchers or []`
and Patch 2 iterates `matchers` directly. Actual empty Matchers are falsy and
iterate zero times; nonempty Matchers are truthy. Therefore their valid empty and
nonempty inputs render identically. None would distinguish them, but is outside
the annotated Matchers input and is not supplied by public registry operations.
A fabricated subclass with contradictory truth and iteration behavior would
also differ, but no documented/repository-supported use of that kind was found.

## Verification plan
Use real Matchers constructed with Matcher and add(), actual plugin registration,
and ConsoleOutput with StringIO. Check empty and populated formatter inputs and
text/JSON dispatcher output using difftest. Do not submit equivalent tests as
differentiating tests if these checks confirm equality. No private attributes,
project monkeypatching, or source inspection is needed.

## Verification results
`difftest /work/test_diff.py` ran six cases: empty/populated text formatting,
empty/populated JSON formatting, and real registry dispatch in text/JSON mode.
All six passed on both Patch 1 and Patch 2, without validity warnings. The four
direct formatter cases failed on base because its interface still takes a Plugin
class; this is a shared change, not a difference between the patches. Dispatcher
cases also passed on base. Probes are retained in equivalence_probes.py rather
than submitted as differentiating tests. No supported distinguishing input was
found for any target.
