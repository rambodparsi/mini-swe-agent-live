from flexget.task import Task
from flexget.utils.qualities import Quality


def test_quality__init__removes_repeated_resolution():
    """Patch 1 removes all repeated resolution markers from clean_text."""
    quality = Quality('720p 720p hdtv')
    assert quality.clean_text == '  '


class TestBackfillLimit:
    config = '''
    tasks:
      seed:
        mock:
          - title: Example Show S01E01
            url: http://localhost/episode1
          - title: Example Show S01E05
            url: http://localhost/episode5
        series:
          - Example Show:
              identified_by: ep
        accept_all: yes
    '''

    def test_wrapper_limits_missing_episodes(self, execute_task):
        """Patch 2 caps backfill without suppressing the next episode."""
        seed = execute_task('seed')
        task = Task(
            seed.manager,
            'limited_backfill',
            config={
                'next_series_episodes': {'backfill': True, 'backfill_limit': 2},
                'series': [{'Example Show': {'identified_by': 'ep'}}],
            },
        )
        task.max_reruns = 0
        task.lock_reruns()
        task.execute()
        assert sorted(entry['title'] for entry in task.all_entries) == [
            'Example Show S01E02',
            'Example Show S01E03',
            'Example Show S01E06',
        ]
