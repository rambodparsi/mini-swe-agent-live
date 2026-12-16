# yt-dlp__yt-dlp-11425

Bug, 485 words · [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) · issue [#6564](https://github.com/yt-dlp/yt-dlp/issues/6564) · PR [#11425](https://github.com/yt-dlp/yt-dlp/pull/11425)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** cookies from Chromium on Linux cannot be decrypted ("UTF-8 decoding failed").
- **Reproduction / failing test:** the command `yt-dlp -vU --cookies-from-browser chromium <url>` with full verbose output (72 of 317 cookies not decrypted). It needs the reporter's browser profile, so no one else can run it.
- **Current behaviour:** stated through the warning and the counts.
- **Expected behaviour:** implicit: the cookies should decrypt.
- **Location hints:** only the CLI option `--cookies-from-browser`; no function or file.
- **Suggested fix:** none.
- **Scope:** unclear, and the statement does not match the fix. The report is from March 2023 (yt-dlp 2023.03.04, `v11` cookies). The fix (Nov 2024) handles the 32-byte hash prefix of newer Chrome cookie databases, which the statement never mentions.
- **Outside the statement:** the issue comments (1,582 words) discuss newer Chrome versions and include a diff to `_decrypt_aes_cbc_multi`.
