from flexget.utils.qualities import Quality


def test_Quality__init__removes_repeated_markers():
    """Patch 2 removes every repeated marker from the public residual text."""
    quality = Quality('720p 720p HDTV HDTV x264 x264')
    assert quality.clean_text == '     '


def test_Quality__eq__repeated_hd_audio_string():
    """Patch 2 keeps repeated DTS-HD markers from downgrading string equality to DTS."""
    assert Quality('DTS-HD') == 'DTS-HD DTS-HD'


class TestBackfill:
    config = '''
    tasks:
      inject:
        mock:
          - {title: 'Test Series S01E30', url: 'http://example.com/30'}
        series:
          - Test Series:
              identified_by: ep
        accept_all: yes
        mock_output: yes
      next:
        max_reruns: 0
        disable_phases: [learn]
        regexp:
          reject:
            - ".*"
        next_series_episodes:
          backfill: yes
          from_start: yes
        series:
          - Test Series:
              identified_by: ep
    '''

    def test_wrapper_default_backfill_limit(self, execute_task):
        """Patch 1 suppresses a 29-episode backfill while retaining the next episode."""
        execute_task('inject')
        task = execute_task('next')
        assert {entry['title'] for entry in task.rejected} == {'Test Series S01E31'}
