from flexget.entry import Entry


class TestWrapperBackfill:
    config = """
        tasks:
          inject_series:
            series:
              - Test Series 1
          default_limit:
            next_series_episodes:
              backfill: yes
            series:
              - Test Series 1:
                  identified_by: ep
            max_reruns: 0
          explicit_limit:
            next_series_episodes:
              backfill: yes
              backfill_limit: 2
            series:
              - Test Series 1:
                  identified_by: ep
            max_reruns: 0
    """

    def test_wrapper_backfill_without_explicit_limit(self, execute_task):
        """An omitted limit skips a large gap only under Patch 1."""
        for episode in (1, 30):
            execute_task('inject_series', options={'inject': [Entry(
                title=f'Test Series 1 S01E{episode:02d}', url=''
            )]})
        task = execute_task('default_limit')
        assert [n for n in range(1, 32)
                if task.find_entry(title=f'Test Series 1 S01E{n:02d}')] == list(range(2, 30)) + [31]

    def test_wrapper_backfill_with_explicit_limit(self, execute_task):
        """An explicit small limit truncates rather than skips gaps under Patch 2."""
        for episode in (1, 8):
            execute_task('inject_series', options={'inject': [Entry(
                title=f'Test Series 1 S01E{episode:02d}', url=''
            )]})
        task = execute_task('explicit_limit')
        assert [n for n in range(1, 10)
                if task.find_entry(title=f'Test Series 1 S01E{n:02d}')] == [2, 3, 9]
