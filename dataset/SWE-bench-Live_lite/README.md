# SWE-bench-Live/SWE-bench-Live — lite split

300 tasks of [SWE-bench-Live/SWE-bench-Live](https://huggingface.co/datasets/SWE-bench-Live/SWE-bench-Live) (split `lite`), saved at dataset revision
`babb27e45e072219195db7a744bbf0d3c1a36e56` with `python -m minilab.scripts.save_dataset`.
This is the version pinned in `minilab/configs/dataset_revision.txt`, which all runs in [`agent_runs/`](../../agent_runs) used.
See the dataset card on Hugging Face for its license and terms.

| File | Content |
|---|---|
| `lite.csv` | the table: one row per task, one column per field; list fields as JSON text |
| `lite.jsonl` | the same rows, one JSON object per line (lists and dates kept as they are) |
| `data/lite-00000-of-00001.parquet` | the original data; `load_dataset("dataset/SWE-bench-Live_lite", split="lite")` |

Columns:

| Column | Type |
|---|---|
| `repo` | Value('string') |
| `pull_number` | Value('string') |
| `instance_id` | Value('string') |
| `issue_numbers` | List(Value('string')) |
| `base_commit` | Value('string') |
| `patch` | Value('string') |
| `test_patch` | Value('string') |
| `problem_statement` | Value('string') |
| `hints_text` | Value('string') |
| `all_hints_text` | Value('string') |
| `commit_urls` | List(Value('string')) |
| `created_at` | Value('timestamp[s]') |
| `commit_url` | Value('string') |
| `test_cmds` | List(Value('string')) |
| `log_parser` | Value('string') |
| `difficulty` | {'files': Value('int64'), 'hunks': Value('int64'), 'lines': Value('int64')} |
| `FAIL_TO_PASS` | List(Value('string')) |
| `PASS_TO_PASS` | List(Value('string')) |
| `rebuild_cmds` | List(Value('string')) |
| `docker_image` | Value('string') |
