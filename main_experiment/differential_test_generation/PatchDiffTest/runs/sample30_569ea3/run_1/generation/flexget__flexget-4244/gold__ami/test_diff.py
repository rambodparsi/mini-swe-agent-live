import pytest
import yaml


class TestWrapperBackfill:
    @pytest.fixture
    def config(self, request):
        backfill = {'backfill': True}
        if request.node.name == 'test_wrapper_explicit_backfill_limit':
            backfill['backfill_limit'] = 2
        series = [{'Test Series 1': {'identified_by': 'ep'}}]
        return yaml.safe_dump({
            'tasks': {
                'seed_first': {
                    'mock': [{'title': 'Test Series 1 S01E01', 'url': 'http://example.com/1'}],
                    'series': series,
                    'accept_all': True,
                },
                'seed_last': {
                    'mock': [{'title': 'Test Series 1 S01E28', 'url': 'http://example.com/28'}],
                    'series': series,
                    'accept_all': True,
                },
                'backfill': {
                    'max_reruns': 0,
                    'disable': ['series'],
                    'next_series_episodes': backfill,
                    'series': series,
                },
            }
        })

    def test_wrapper_default_backfill_limit(self, execute_task):
        """An omitted limit suppresses large gaps only in Patch 1."""
        execute_task('seed_first')
        execute_task('seed_last')
        task = execute_task('backfill')
        assert task.find_entry(title='Test Series 1 S01E02')

    def test_wrapper_explicit_backfill_limit(self, execute_task):
        """A small explicit limit truncates the gap only in Patch 2."""
        execute_task('seed_first')
        execute_task('seed_last')
        task = execute_task('backfill')
        assert {e['title'] for e in task.entries} == {
            'Test Series 1 S01E02',
            'Test Series 1 S01E03',
            'Test Series 1 S01E29',
        }
