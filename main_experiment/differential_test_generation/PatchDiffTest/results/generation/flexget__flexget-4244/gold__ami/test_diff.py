import pytest


class TestWrapperBackfill:
    @pytest.fixture
    def config(self):
        return """
        tasks:
          seed_large_gap:
            mock:
              - {title: 'Backfill Show S02E01', url: 'http://example.test/1'}
              - {title: 'Backfill Show S02E40', url: 'http://example.test/40'}
            series: [Backfill Show]
            accept_all: true
          seed_small_gap:
            mock:
              - {title: 'Backfill Show S02E01', url: 'http://example.test/1'}
              - {title: 'Backfill Show S02E08', url: 'http://example.test/8'}
            series: [Backfill Show]
            accept_all: true
          default_limit:
            next_series_episodes: {backfill: true}
            series: [Backfill Show]
            max_reruns: 0
          explicit_limit:
            next_series_episodes: {backfill: true, backfill_limit: 2}
            series: [Backfill Show]
            max_reruns: 0
        """

    def test_wrapper_default_backfill_limit(self, execute_task):
        """An omitted limit leaves a large gap unrestricted only in Patch 2."""
        execute_task('seed_large_gap')
        task = execute_task('default_limit')
        assert task.find_entry(title='Backfill Show S02E02') is not None

    def test_wrapper_explicit_backfill_limit(self, execute_task):
        """An explicit limit truncates a small gap rather than skipping it in Patch 2."""
        execute_task('seed_small_gap')
        task = execute_task('explicit_limit')
        titles = {entry['title'] for entry in task.entries}
        assert titles.intersection(
            {'Backfill Show S02E%02d' % episode for episode in range(2, 8)}
        ) == {'Backfill Show S02E02', 'Backfill Show S02E03'}
