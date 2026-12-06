import pytest
from jinja2 import Template

from minilab.scripts.label_tasks import FIELDS, PROMPTS, parse


def test_parse_keeps_valid_labels_and_marks_the_rest_invalid():
    answer = 'Sure:\n{"solution_in_description": {"label": "partial", "reason": "r", "evidence": "e"},'
    answer += ' "location_file": {"label": "file"}, "location_function": {"label": "keywords"}}'
    labels = parse(answer, "T3_solution_location")
    assert {k: v["label"] for k, v in labels.items()} == {
        "solution_in_description": "partial", "location_file": "invalid", "location_function": "keywords", "location_line": "invalid"
    }  # fmt: skip
    assert parse("not json", "T1_task_type")["task_type"]["label"] == "invalid"


@pytest.mark.parametrize(
    ("prompt", "sees_patch"),
    [
        ("T1_task_type", False),
        ("T2a_clarity", False),
        ("T2b_description_quality", True),
        ("T3_solution_location", True),
    ],
)
def test_prompts_show_the_gold_patch_only_where_the_source_did(prompt, sees_patch):
    text = Template((PROMPTS / f"{prompt}.txt").read_text()).render(repo="o/r", issue="ISSUE-TEXT", patch="PATCH-TEXT")
    assert "ISSUE-TEXT" in text and ("PATCH-TEXT" in text) == sees_patch
    assert "{#" not in text and all(f'"{field}"' in text for field in FIELDS[prompt])
