import json
from io import BytesIO

from sqllineage.cli import main
from sqllineage.drawing import app
from sqllineage.runner import LineageRunner


def test_wrapper_orders_paths_by_intermediate_column():
    """Patch 2 orders converging paths by the intermediate rather than source column."""
    sql = (
        "insert into z select c from a; "
        "insert into b select c from y; "
        "insert into final select c from z union all select c from b"
    )
    paths = [tuple(map(str, path)) for path in LineageRunner(sql).get_column_lineage()]
    assert paths == [
        ("<default>.a.c", "<default>.z.c", "<default>.final.c"),
        ("<default>.y.c", "<default>.b.c", "<default>.final.c"),
    ]


def test_main_resolves_outer_named_column(capsys):
    """Patch 1 keeps an inner joined subquery out of outer named-column resolution."""
    sql = (
        "insert into dst select x from "
        "(select a.x from a join (select x from b) t on a.x=t.x) sub"
    )
    main(["-e", sql, "-l", "column"])
    assert capsys.readouterr().out == (
        "<default>.dst.x <- sub.x <- <default>.a.x\n"
    )


def test_call_eval_expands_only_projected_subquery_columns():
    """Patch 1 excludes inner joined columns when evaluating a WSGI wildcard request."""
    sql = (
        "insert into dst select * from "
        "(select a.x from a join (select y from b) t on a.id=t.y) sub"
    )
    body = json.dumps({"e": sql}).encode("utf-8")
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
    assert statuses == ["200 OK"]
    payload = json.loads(b"".join(response))
    target_columns = {
        item["data"]["id"]
        for item in payload["column"]
        if item["data"].get("type") == "Column"
        and item["data"].get("parent") == "<default>.dst"
    }
    assert target_columns == {"<default>.dst.x"}
