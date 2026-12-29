from flexget.utils.qualities import Quality


def test_Quality__init__repeated_markers():
    """Check whether construction leaves a repeated resolution in clean_text."""
    assert Quality('720p 720p HDTV').clean_text == ' 720p '


def test_Quality__eq__overlapping_audio_markers():
    """Check equality when repeated DTS-HD markers also match DTS."""
    assert Quality('dtshd') == 'dts-hd dts-hd'


class TestTask:
    config = '''
    tasks:
      limited:
        next_series_episodes:
          backfill: true
          backfill_limit: 2
        series:
          - Backfill Limit Acceptance Fixture:
              identified_by: ep
    '''

    def test_wrapper_accepts_backfill_limit(self, execute_task):
        """Check whether wrapped task execution accepts the new backfill option."""
        task = execute_task('limited')
        assert task.config['next_series_episodes']['backfill_limit'] == 2
