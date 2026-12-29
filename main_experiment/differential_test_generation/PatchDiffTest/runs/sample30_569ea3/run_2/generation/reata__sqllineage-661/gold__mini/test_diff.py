"""Public-interface regression tests distinguishing the supplied patches."""

import json
from io import BytesIO

from sqllineage.cli import main
from sqllineage.drawing import app
from sqllineage.runner import LineageRunner


def test_wrapper_sorts_paths_from_target_to_source():
    """Patch 2 orders divergent intermediate CTE columns before source columns."""
    runner = LineageRunner(
        "WITH aa AS (SELECT v FROM zsrc), zz AS (SELECT v FROM asrc) "
        "INSERT INTO dst SELECT v FROM aa UNION ALL SELECT v FROM zz"
    )
    assert [tuple(map(str, path)) for path in runner.get_column_lineage()] == [
        ("<default>.zsrc.v", "aa.v", "<default>.dst.v"),
        ("<default>.asrc.v", "zz.v", "<default>.dst.v"),
    ]


def test_eval_does_not_project_columns_from_a_nested_join_subquery():
    """Patch 1 does not expand a nested joined subquery into extra target columns."""
    runner = LineageRunner(
        "INSERT INTO dst SELECT * FROM "
        "(SELECT f.a FROM foo f JOIN (SELECT b FROM bar) j ON f.a=j.b) sub"
    )
    # This public call triggers lazy evaluation and wildcard expansion.
    destinations = {str(path[-1]) for path in runner.get_column_lineage()}
    assert destinations == {"<default>.dst.a"}


def test_main_column_output_has_no_dangling_nested_join_wildcard(capsys):
    """Patch 1 omits the isolated wildcard line left by an inner base-table join."""
    main(
        [
            "-e",
            "INSERT INTO dst SELECT * FROM "
            "(SELECT foo.id, bar.val FROM foo JOIN bar ON foo.id = bar.id) sub",
            "-l",
            "column",
        ]
    )
    assert capsys.readouterr().out.splitlines() == [
        "<default>.dst.id <- sub.id <- <default>.foo.id",
        "<default>.dst.val <- sub.val <- <default>.bar.val",
    ]


def test_SQLLineageApp__call__keeps_wildcard_edges_inside_subquery():
    """Patch 1's WSGI graph has no wildcard edge bypassing the derived table."""
    body = json.dumps(
        {
            "e": "INSERT INTO dst SELECT * FROM "
            "(SELECT * FROM foo JOIN bar USING (id)) sub"
        }
    ).encode("utf-8")
    statuses = []
    response = app(
        {
            "REQUEST_METHOD": "POST",
            "PATH_INFO": "/lineage",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": BytesIO(body),
        },
        lambda status, headers: statuses.append(status),
    )
    payload = json.loads(b"".join(response))
    assert statuses == ["200 OK"]
    edges = {
        (element["data"]["source"], element["data"]["target"])
        for element in payload["column"]
        if "source" in element["data"]
    }
    assert edges == {
        ("<default>.bar.*", "sub.*"),
        ("<default>.foo.*", "sub.*"),
        ("sub.*", "<default>.dst.*"),
    }
