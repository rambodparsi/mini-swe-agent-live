import json
from io import BytesIO

from sqllineage.cli import main
from sqllineage.drawing import app
from sqllineage.runner import LineageRunner


def test_wrapper_orders_paths_by_intermediate_columns():
    """Patch 2 orders intermediate columns before distinct source columns."""
    runner = LineageRunner(
        'insert into dst select val from ('
        'select val from (select x as val from zsrc) a union all '
        'select val from (select x as val from asrc) z) s'
    )
    assert [tuple(map(str, path)) for path in runner.get_column_lineage()] == [
        ('<default>.zsrc.x', 'a.val', 's.val', '<default>.dst.val'),
        ('<default>.asrc.x', 'z.val', 's.val', '<default>.dst.val'),
    ]


def test_main_resolves_column_above_nested_using_join(capsys):
    """Patch 1 retains the derived-table parent above a nested USING join."""
    main([
        '-e',
        'insert into dst select id from (select * from a join b using(id)) s',
        '-l', 'column',
    ])
    assert capsys.readouterr().out == '<default>.dst.id <- s.id\n'


def test___call___and__eval_expand_only_derived_columns():
    """Patch 1 avoids leaking an inner joined table's wildcard into the graph."""
    body = json.dumps({
        'e': 'insert into dst select * from '
             '(select a.id, b.val from a join b on a.id=b.id) s',
    }).encode('utf-8')
    statuses = []
    response = app({
        'REQUEST_METHOD': 'POST',
        'PATH_INFO': '/lineage',
        'CONTENT_LENGTH': str(len(body)),
        'wsgi.input': BytesIO(body),
    }, lambda status, headers: statuses.append(status))
    payload = json.loads(b''.join(response))
    assert statuses == ['200 OK']
    assert {
        item['data']['id'] for item in payload['column']
        if item['data'].get('type') == 'Column'
    } == {
        '<default>.a.id', '<default>.b.val',
        '<default>.dst.id', '<default>.dst.val', 's.id', 's.val',
    }
