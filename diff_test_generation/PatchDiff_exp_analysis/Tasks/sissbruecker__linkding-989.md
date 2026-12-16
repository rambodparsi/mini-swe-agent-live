# sissbruecker__linkding-989

Bug, 141 words · [sissbruecker/linkding](https://github.com/sissbruecker/linkding) · issue [#883](https://github.com/sissbruecker/linkding/issues/883) · PR [#989](https://github.com/sissbruecker/linkding/pull/989)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** deleting a bookmark leaves its preview image on disk.
- **Reproduction / failing test:** prose steps only (enable Preview Images, create a bookmark, remove it), confirmed on a clean install.
- **Current behaviour:** "the related preview image (in the **previews** directory) is not removed."
- **Expected behaviour:** "removing a bookmark should delete the corresponding preview image, as it is no longer used afterwards."
- **Location hints:** feature and folder names only (Preview Images, `previews`); none in the code.
- **Suggested fix:** weak: the issue compares this with HTML snapshots, which are deleted properly.
- **Scope:** partial. It assumes the image is "no longer used afterwards" and says nothing about other bookmarks with the same URL sharing the file. That is exactly where gold and mini differ (L4).
