import json
from io import StringIO

from sqllineage.cli import main
from sqllineage.drawing import app
from sqllineage.runner import LineageRunner


def test_wrapper_get_column_lineage_path_order():
    """Patch 2 sorts by intermediate columns before comparing source columns."""
    runner = LineageRunner(
        'insert into tgt select x from (select x from z) aa '
        'union all select x from (select x from a) zz'
    )
    assert [tuple(map(str, path)) for path in runner.get_column_lineage()] == [
        ('<default>.z.x', 'aa.x', '<default>.tgt.x'),
        ('<default>.a.x', 'zz.x', '<default>.tgt.x'),
    ]


def test_runner__eval_unresolved_wildcard_paths():
    """Patch 1 keeps unresolved wildcard paths inside the derived-table scope."""
    runner = LineageRunner(
        'insert into tgt select * from '
        '(select * from a join b using (id)) sub'
    )
    assert {tuple(map(str, path)) for path in runner.get_column_lineage()} == {
        ('<default>.a.*', 'sub.*', '<default>.tgt.*'),
        ('<default>.b.*', 'sub.*', '<default>.tgt.*'),
    }


def test_main_nested_join_subquery_column(capsys):
    """Patch 1 prints no shortcut around the enclosing derived table."""
    main([
        '-e',
        'insert into tgt select name from '
        '(select a.id, bb.name from a join (select name from b) bb '
        'on a.id=bb.name) sub',
        '-l', 'column',
    ])
    assert capsys.readouterr().out == (
        '<default>.tgt.name <- sub.name <- bb.name <- <default>.b.name\n'
    )


def test_app__call__resolved_wildcard_nodes():
    """Patch 1 omits the isolated inner-table wildcard from the HTTP graph."""
    body = json.dumps({
        'e': 'insert into tgt select * from '
             '(select a.id, b.name from a join b on a.id=b.id) sub'
    })
    statuses = []

    def start_response(status, headers):
        statuses.append(status)

    response = app({
        'REQUEST_METHOD': 'POST',
        'PATH_INFO': '/lineage',
        'CONTENT_LENGTH': str(len(body)),
        'wsgi.input': StringIO(body),
    }, start_response)
    graph = json.loads(b''.join(response))
    assert statuses == ['200 OK']
    assert {
        item['data']['id'] for item in graph['column']
        if 'source' not in item['data']
    } == {
        '<default>.a', '<default>.a.id',
        '<default>.b', '<default>.b.name',
        '<default>.tgt', '<default>.tgt.id', '<default>.tgt.name',
        'sub', 'sub.id', 'sub.name',
    }
