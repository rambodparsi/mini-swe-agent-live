# wireservice__csvkit-1274

Feature, 95 words · [wireservice/csvkit](https://github.com/wireservice/csvkit) · issue [#1267](https://github.com/wireservice/csvkit/issues/1267) · PR [#1274](https://github.com/wireservice/csvkit/pull/1274)

Source: the `problem_statement` field of `dataset/SWE-bench-Live_lite/lite.jsonl`. Field definitions and the cross-task table are in [Task_content_summary.md](Task_content_summary.md).

- **Summary:** `in2csv` should add a UTF-8 byte order mark so that Excel recognises the encoding.
- **Reproduction / failing test:** none. The only command is the workaround `echo -ne "\xEF\xBB\xBF" | cat - data.csv > data-with-BOM.csv`.
- **Current behaviour:** stated as Excel's behaviour: Excel "doesn't recognise that it is UTF-8 encoded without a Byte Order Mark."
- **Expected behaviour:** "Would be great if in2csv could incorporate this as standard in the csv output if possible."
- **Location hints:** the tool `in2csv`.
- **Suggested fix:** yes: prepend the BOM bytes.
- **Scope:** ambiguous. "As standard" could mean always on or an option, and the issue covers only `in2csv`. The merged fix is an opt-in flag on almost every tool. That choice was made in the comments, where the maintainer suggested `csvformat` and named `--add-bom`.
