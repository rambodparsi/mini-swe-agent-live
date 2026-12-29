# Patch comparison

The supplied patches have identical added and removed Python code. Their differences are limited to diff metadata: index identifiers and hunk headers (line numbers and contextual labels). Those differences do not affect the resulting module's behavior.

## Targets and public-interface relationships

- `TikTok::_query_api`: Both versions parse the same JSON success envelope, apply the supplied data schema, and return the validated data. Both handle API error messages identically. Public live-stream discovery reaches this helper through `_get_streams_live`. Success responses, error responses, empty messages, and invalid response schemas cannot distinguish the patches.
- `TikTok::_get_streams_live`: Both versions send the same request and validate the same live-room structure. They set identical metadata, handle offline and inaccessible streams identically, and construct the same HTTP streams and quality weights. Public stream discovery on a matched live URL reaches this method. Online, offline, missing optional fields, and multiple-quality responses cannot distinguish the patches.
- `TikTok::_get_streams_video`: Both versions extract the same HTML hydration script, validate identical video data, handle missing data and error messages identically, and return the same video stream and metadata. Public stream discovery on a matched video URL reaches this method. Successful hydration, missing scripts, and unsuccessful video responses cannot distinguish the patches.
- `TikTok::_get_streams`: Both versions use identical URL matchers and dispatch live and video URLs to the same respective implementations. Public stream discovery therefore has the same behavior for both URL classes, including the same downstream errors and stream results.

## Test decision

No input reveals a semantic difference in these targets: all relevant implementation code and dependencies between the targets are identical. No differential tests are included, because an assertion that passes with exactly one patch would require a difference unrelated to the supplied semantic changes. The empty test file is submitted to `difftest` to record that there are no differential test cases.
