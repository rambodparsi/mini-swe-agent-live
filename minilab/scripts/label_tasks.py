"""LLM labels for the task tables, one run per table, prompts in minilab/configs/labeling/.

python -m minilab.scripts.label_tasks sample                   # stratified pilot sample → task_analysis/label_sample.txt
python -m minilab.scripts.label_tasks run T1 --tasks task_analysis/label_sample.txt   # task type
python -m minilab.scripts.label_tasks run T2 --tasks ...        # clarity (issue only) + description quality (issue + gold patch)
python -m minilab.scripts.label_tasks run T3 --tasks ...        # solution in description + location (issue + gold patch)
python -m minilab.scripts.label_tasks collect                  # → task_analysis/labels.csv and label_review.csv

Every answer is saved with its prompt, model and cost in task_analysis/llm_labels/<prompt>/<task>.json; existing answers
are kept (a run resumes), so a new model or prompt needs a new --out folder.
"""

import concurrent.futures
import csv
import json
import random
import time
from pathlib import Path

import typer
from jinja2 import Template

app = typer.Typer(add_completion=False)
PROMPTS = Path(__file__).parents[1] / "configs" / "labeling"
RUNS = {"T1": ["T1_task_type"], "T2": ["T2a_clarity", "T2b_description_quality"], "T3": ["T3_solution_location"]}
FIELDS = {
    "T1_task_type": {"task_type": ["bug_fix", "feature_request", "refactoring", "other"]},
    "T2a_clarity": {"clarity": ["0", "1", "2", "3"]},
    "T2b_description_quality": {"description_quality": ["nl_enough", "repro", "partial_repro", "insufficient"]},
    "T3_solution_location": {
        "solution_in_description": ["none", "partial", "complete_nl", "exact_patch", "misleading"],
        **{f"location_{g}": ["nl_exact", "stack_trace", "keywords", "none"] for g in ["file", "function", "line"]},
    },
}


def load_rows(dataset: Path, split: str) -> dict[str, dict]:
    from datasets import load_dataset

    return {r["instance_id"]: r for r in load_dataset(str(dataset), split=split)}


def parse(text: str, prompt: str) -> dict[str, dict]:
    """The answer's labels, checked against the allowed classes ('invalid' otherwise)."""
    try:
        answer = json.loads(text[text.index("{") : text.rindex("}") + 1])
    except ValueError:
        answer = {}
    out = {}
    for field, classes in FIELDS[prompt].items():
        item = answer.get(field) if isinstance(answer.get(field), dict) else {}
        label = str(item.get("label", "")).strip()
        out[field] = {
            "label": label if label in classes else "invalid",
            "reason": item.get("reason", ""),
            "evidence": item.get("evidence", ""),
        }
    return out


def label_one(row: dict, prompt: str, out: Path, model: str, effort: str, mock: str | None) -> float:
    import litellm

    file = out / prompt / f"{row['instance_id']}.json"
    if file.exists():
        return 0.0
    text = Template((PROMPTS / f"{prompt}.txt").read_text()).render(
        repo=row["repo"], issue=row["problem_statement"], patch=row["patch"]
    )
    t0 = time.time()
    kwargs = {"mock_response": mock} if mock is not None else {"reasoning_effort": effort, "drop_params": True}
    response = litellm.completion(
        model=model, messages=[{"role": "user", "content": text}], response_format={"type": "json_object"}, **kwargs
    )
    answer = response.choices[0].message.content or ""
    cost = 0.0 if mock is not None else litellm.completion_cost(response)
    file.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "instance_id": row["instance_id"], "prompt_file": f"{prompt}.txt", "model": model, "reasoning_effort": effort,
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "seconds": round(time.time() - t0, 1), "cost": cost,
        "usage": dict(response.usage) if getattr(response, "usage", None) else {}, "labels": parse(answer, prompt),
        "raw_answer": answer, "prompt": text,
    }  # fmt: skip
    file.write_text(json.dumps(record, indent=1, default=str))
    return cost


@app.command()
def sample(
    n: int = typer.Option(45, "-n", help="Tasks in the sample"),
    seed: int = typer.Option(42, "--seed"),
    profile: Path = typer.Option(
        Path("task_analysis/T1_task_profile.csv"), "--profile", help="Groups per task (task_tables)"
    ),
    out: Path = typer.Option(Path("task_analysis/label_sample.txt"), "--out"),
) -> None:
    """Stratified by outcome group (every group at least min(5, its size)), spread over repositories."""
    rows = list(csv.DictReader(profile.open()))
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r["group"] if r["gold_passes"] == "True" else "gold_fails", []).append(r)
    rng = random.Random(seed)
    quota = {g: max(min(5, len(m)), round(n * len(m) / len(rows))) for g, m in groups.items()}
    while sum(quota.values()) > n:
        quota[max(quota, key=lambda g: quota[g] - min(5, len(groups[g])))] -= 1
    chosen = []
    for g, members in sorted(groups.items()):
        rng.shuffle(members)
        seen, picked = set(), []
        for r in members + members:  # first pass: one task per repository; second pass fills up
            if (
                len(picked) < quota[g]
                and r["instance_id"] not in {p["instance_id"] for p in picked}
                and (r["repo"] not in seen or len(picked) >= len({m["repo"] for m in members}))
            ):
                picked.append(r)
                seen.add(r["repo"])
        chosen += picked
        print(f"  {g}: {len(picked)} of {len(members)}")
    out.write_text(
        f"# {len(chosen)} tasks, stratified by outcome group, seed {seed}\n"
        + "".join(sorted(r["instance_id"] + "\n" for r in chosen))
    )
    print(f"{out}: {len(chosen)} tasks")


@app.command()
def run(
    table: str = typer.Argument(..., help="T1, T2 or T3"),
    tasks: Path | None = typer.Option(None, "--tasks", help="File with instance ids (default: all tasks)"),
    dataset: Path = typer.Option(Path("dataset/SWE-bench-Live_lite"), "--dataset"),
    split: str = typer.Option("lite", "--split"),
    model: str = typer.Option("openai/gpt-5.1", "-m", "--model"),
    effort: str = typer.Option("medium", "--reasoning-effort"),
    workers: int = typer.Option(8, "-w", "--workers"),
    out: Path = typer.Option(Path("task_analysis/llm_labels"), "--out"),
    mock: str | None = typer.Option(None, "--mock-response", help="Fixed answer instead of an API call (for testing)"),
) -> None:
    rows = load_rows(dataset, split)
    ids = (
        [line.strip() for line in tasks.read_text().splitlines() if line.strip() and not line.startswith("#")]
        if tasks
        else sorted(rows)
    )
    for prompt in RUNS[table]:
        todo = [i for i in ids if not (out / prompt / f"{i}.json").exists()]
        print(f"{prompt}: {len(ids) - len(todo)} done, {len(todo)} to label with {model} ({effort})")
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            cost = sum(executor.map(lambda i: label_one(rows[i], prompt, out, model, effort, mock), todo))
        invalid = sum(
            v["label"] == "invalid"
            for i in ids
            for v in json.loads((out / prompt / f"{i}.json").read_text())["labels"].values()
        )
        print(f"{prompt}: done · cost ${cost:.2f} · invalid labels {invalid}")


@app.command()
def collect(
    out: Path = typer.Option(Path("task_analysis/llm_labels"), "--labels", help="Folder of saved answers"),
    labels_csv: Path = typer.Option(Path("task_analysis/labels.csv"), "--csv"),
    review_csv: Path = typer.Option(Path("task_analysis/label_review.csv"), "--review"),
) -> None:
    """labels.csv (one column per label, read by task_tables) and label_review.csv (label, reason, evidence, and an
    empty 'your_label' column per task and field, for the manual review)."""
    columns = [f for fields in FIELDS.values() for f in fields]
    labels: dict[str, dict[str, str]] = {}
    review = []
    for prompt, fields in FIELDS.items():
        for file in sorted((out / prompt).glob("*.json")):
            record = json.loads(file.read_text())
            for field in fields:
                item = record["labels"][field]
                labels.setdefault(record["instance_id"], {})[field] = item["label"]
                review.append({"instance_id": record["instance_id"], "field": field, "llm_label": item["label"], "your_label": "",
                               "reason": item["reason"], "evidence": item["evidence"], "model": record["model"]})  # fmt: skip
    old = {r["instance_id"]: r for r in csv.DictReader(labels_csv.open())} if labels_csv.exists() else {}
    with labels_csv.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["instance_id", *columns])
        writer.writeheader()
        for task in sorted(set(old) | set(labels)):
            writer.writerow({"instance_id": task, **{c: labels.get(task, {}).get(c, "") for c in columns}})
    with review_csv.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["instance_id", "field", "llm_label", "your_label", "reason", "evidence", "model"]
        )
        writer.writeheader()
        writer.writerows(sorted(review, key=lambda r: (r["instance_id"], columns.index(r["field"]))))
    print(f"{labels_csv}: {len(labels)} labelled tasks · {review_csv}: {len(review)} labels to review")


if __name__ == "__main__":
    app()
