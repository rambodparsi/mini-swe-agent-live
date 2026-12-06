"""Save one split of the dataset in the repository as a table (CSV and JSON Lines) plus the original parquet file.

python -m minilab.scripts.save_dataset                       # lite split at the revision in configs/dataset_revision.txt
python -m minilab.scripts.save_dataset --source data/SWE-bench-Live   # from the local copy instead of Hugging Face

writes dataset/<name>_<split>/: <split>.csv (one row per task, lists as JSON text), <split>.jsonl, README.md (version,
columns) and data/<split>-00000-of-00001.parquet, so load_dataset("dataset/<name>_<split>", split="<split>") works.
"""

import csv
import json
import sys
from pathlib import Path

import typer

app = typer.Typer(add_completion=False)
RECORD = Path(__file__).parents[1] / "configs" / "dataset_revision.txt"


def cell(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, default=str)


@app.command()
def main(
    split: str = typer.Option("lite", "--split", help="Dataset split"),
    source: str = typer.Option(
        "", "--source", help="Local dataset copy (default: Hugging Face at the recorded revision)"
    ),
    out_root: Path = typer.Option(Path("dataset"), "--out", help="Folder to write <name>_<split>/ into"),
) -> None:
    from datasets import load_dataset

    name, pinned = RECORD.read_text().split()
    rows = load_dataset(source or name, split=split, **({} if source else {"revision": pinned}))
    revision = (
        pinned
        if not source
        else (Path(source) / "REVISION").read_text().strip()
        if (Path(source) / "REVISION").exists()
        else "unknown (local copy without REVISION)"
    )
    out = out_root / f"{name.split('/')[-1]}_{split}"
    if out.exists():
        raise SystemExit(f"{out} exists; remove it first to save again")
    (out / "data").mkdir(parents=True)
    rows.to_parquet(out / "data" / f"{split}-00000-of-00001.parquet")
    columns = rows.column_names
    csv.field_size_limit(sys.maxsize)
    with (out / f"{split}.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows([cell(r[c]) for c in columns] for r in rows)
    with (out / f"{split}.jsonl").open("w") as f:
        f.writelines(json.dumps(r, default=str) + "\n" for r in rows)

    types = {c: str(t) for c, t in rows.features.items()}
    sizes = {p.name: p.stat().st_size for p in [*out.glob("*.*"), *(out / "data").glob("*")]}
    (out / "README.md").write_text(
        f"""# {name} — {split} split

{len(rows)} tasks of [{name}](https://huggingface.co/datasets/{name}) (split `{split}`), saved at dataset revision
`{revision}` with `python -m minilab.scripts.save_dataset{f" --split {split}" if split != "lite" else ""}`.
{"This is the version pinned in `minilab/configs/dataset_revision.txt`, which all runs in [`agent_runs/`](../../agent_runs) used." if revision == pinned else "⚠ This is not the version pinned in `minilab/configs/dataset_revision.txt` (`" + pinned + "`)."}
See the dataset card on Hugging Face for its license and terms.

| File | Content |
|---|---|
| `{split}.csv` | the table: one row per task, one column per field; list fields as JSON text |
| `{split}.jsonl` | the same rows, one JSON object per line (lists and dates kept as they are) |
| `data/{split}-00000-of-00001.parquet` | the original data; `load_dataset("dataset/{out.name}", split="{split}")` |

Columns:

| Column | Type |
|---|---|
"""
        + "\n".join(f"| `{c}` | {types[c]} |" for c in columns)
        + "\n"
    )
    for file, size in sorted(sizes.items()):
        print(f"  {file}: {size / 1e6:.1f} MB" + ("  ⚠ over GitHub's 50 MB warning size" if size > 50e6 else ""))
    print(f"{out}: {len(rows)} rows, {len(columns)} columns")


if __name__ == "__main__":
    app()
