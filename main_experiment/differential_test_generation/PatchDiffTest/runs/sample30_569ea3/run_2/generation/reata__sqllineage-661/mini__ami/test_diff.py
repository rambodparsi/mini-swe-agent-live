"""Public-interface regression tests distinguishing the supplied patches."""

import json
from io import BytesIO

from sqllineage.cli import main
from sqllineage.drawing import app
from sqllineage.runner import LineageRunner


def test_wrapper_orders_intermediate_columns_before_sources():
    """Patch 2 sorts complete paths, rather than just their endpoints."""
    runner = LineageRunner(
        'insert into dest select c from '
        '(select val as c from (select a as val from z) aa '
        'union all select val as c from (select a as val from a) zz) sub'
    )
    paths = [tuple(str(column) for column in path)
             for path in runner.get_column_lineage()]
    assert paths == [
        ('<default>.z.a', 'aa.val', 'sub.c', '<default>.dest.c'),
        ('<default>.a.a', 'zz.val', 'sub.c', '<default>.dest.c'),
    ]


def test_main_resolves_missing_outer_column_to_subquery(capsys):
    """Patch 1 keeps an unresolved outer column scoped to its derived table."""
    main([
        '-e',
        'insert into dest select b from '
        '(select x.a from x join y on x.id=y.id) sub',
        '-l', 'column',
    ])
    assert capsys.readouterr().out == '<default>.dest.b <- sub.b\n'


def test___call___eval_nested_join_wildcard_scope():
    """Patch 1 prevents an inner joined-table wildcard leaking into the WSGI graph."""
    payload = json.dumps({
        'e': 'insert into dest select * from '
             '(select x.a, y.b from x join y on x.id=y.id) sub',
        'p': 5000,
    }).encode('utf-8')
    response = app({
        'REQUEST_METHOD': 'POST',
        'PATH_INFO': '/lineage',
        'CONTENT_LENGTH': str(len(payload)),
        'wsgi.input': BytesIO(payload),
    }, lambda status, headers: None)
    data = json.loads(b''.join(response))
    columns = {
        node['data']['id'] for node in data['column']
        if node['data'].get('type') == 'Column'
    }
    assert columns == {
        '<default>.dest.a', '<default>.dest.b',
        '<default>.x.a', '<default>.y.b', 'sub.a', 'sub.b',
    }
