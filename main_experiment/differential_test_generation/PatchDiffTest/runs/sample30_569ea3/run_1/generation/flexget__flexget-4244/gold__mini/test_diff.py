from flexget.utils.qualities import Quality


def test_Quality__init__removes_repeated_markers():
    """Patch 2 removes every repeated marker from public clean_text."""
    quality = Quality('720p 720p HDTV HDTV x264 x264 DTS DTS')
    assert quality.clean_text == '       '


def test_Quality__eq__repeated_overlapping_audio_markers():
    """Patch 2 preserves DTS-HD equality when an overlapping audio marker repeats."""
    assert Quality('dtshd') == 'dts-hd dts-hd'


class TestDefaultBackfill:
    config = '''
    tasks:
      inject:
        mock:
          - {title: 'Test Series S01E01', url: 'http://example.com/1'}
          - {title: 'Test Series S01E28', url: 'http://example.com/28'}
        series:
          - Test Series
        accept_all: yes
      next:
        if:
          - "True": reject
        next_series_episodes:
          backfill: yes
        series:
          - Test Series
    '''

    def test_wrapper_default_limit_skips_large_gap(self, execute_task):
        """Patch 1 skips an oversized backfill gap while retaining the next episode."""
        execute_task('inject')
        task = execute_task('next')
        assert {entry['title'] for entry in task.all_entries} == {'Test Series S01E29'}


class TestExplicitBackfill:
    config = '''
    tasks:
      inject:
        mock:
          - {title: 'Small Gap S01E01', url: 'http://example.com/small1'}
          - {title: 'Small Gap S01E04', url: 'http://example.com/small4'}
        series:
          - Small Gap
        accept_all: yes
      next:
        if:
          - "True": reject
        next_series_episodes:
          backfill: yes
          backfill_limit: 1
        series:
          - Small Gap
    '''

    def test_wrapper_explicit_backfill_limit(self, execute_task):
        """Patch 1 accepts a custom limit and suppresses a two-episode gap."""
        execute_task('inject')
        task = execute_task('next')
        assert {entry['title'] for entry in task.all_entries} == {'Small Gap S01E05'}
