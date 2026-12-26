import json

from datamodel_code_generator.__main__ import main


def test_main_preserves_distinct_quoted_enum_values(tmp_path):
    """Check whether quote stripping selects an earlier, distinct enum member."""
    schema = {
        "title": "Container",
        "type": "object",
        "properties": {
            "choice": {
                "type": "string",
                "enum": ['"x"', "x"],
                "default": "x",
            }
        },
    }
    source = tmp_path / "schema.json"
    output = tmp_path / "model.py"
    source.write_text(json.dumps(schema))
    result = main([
        "--input", str(source),
        "--input-file-type", "jsonschema",
        "--output", str(output),
        "--set-default-enum-member",
        "--disable-timestamp",
    ])
    assert result == 0
    assignment = [line for line in output.read_text().splitlines() if "choice:" in line]
    assert assignment == ["    choice: Optional[Choice] = Choice.x"]
