"""Public-interface regression tests for nested JOIN scope."""

import json
from io import StringIO

from sqllineage.cli import main
from sqllineage.core.metadata.dummy import DummyMetaDataProvider
from sqllineage.drawing import app
from sqllineage.runner import LineageRunner


def test_wrapper_eval_metadata_does_not_expand_inner_join_table():
    """Check whether outer wildcard expansion imports metadata from an inner JOIN."""
    runner = LineageRunner(
        "insert into dst select * from "
        "(select a.x from a join b on a.id=b.id) sq",
        metadata_provider=DummyMetaDataProvider(
            {"<default>.a": ["x", "id"], "<default>.b": ["y", "id"]}
        ),
    )

    paths = {tuple(str(column) for column in path)
             for path in runner.get_column_lineage()}

    assert paths == {("<default>.a.x", "sq.x", "<default>.dst.x")}


def test_main_preserves_derived_wildcard_boundary(capsys):
    """Check whether an unresolved inner JOIN wildcard bypasses its derived table."""
    main([
        "-e",
        "insert into dst select * from "
        "(select a.* from a join b on a.id=b.id) sq",
        "-l", "column",
    ])

    assert capsys.readouterr().out.splitlines() == [
        "<default>.dst.* <- sq.* <- <default>.a.*"
    ]


def test_SQLLineageApp__call__keeps_joined_subquery_projection_scoped():
    """Check whether a joined nested subquery adds an unprojected target column."""
    body = json.dumps({
        "e": "insert into dst select * from "
             "(select a.x from a join (select b.y from b) bs on a.id=bs.y) sq",
        "p": 5000,
    })
    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/lineage",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": StringIO(body),
    }
    statuses = []
    response = b"".join(app(environ, lambda status, headers: statuses.append(status)))

    assert statuses == ["200 OK"]
    column_data = (item["data"] for item in json.loads(response)["column"])
    target_columns = {
        data["id"] for data in column_data
        if data.get("type") == "Column" and data.get("parent") == "<default>.dst"
    }
    assert target_columns == {"<default>.dst.x"}
