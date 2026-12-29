import pytest

from flexget.components.parsing.parsers.parser_guessit import ParserGuessit
from flexget.task import Task
from flexget.utils.qualities import Quality


def test_Quality__init__retains_repeated_resolution():
    """Patch 1 retains a repeated resolution marker in the cleaned title."""
    quality = Quality('Movie.720p.720p.HDTV')
    assert quality.clean_text == 'Movie..720p.'


def test_Quality__eq__overlapping_audio_aliases():
    """Only Patch 1 interprets a leftover repeated DTS-HD alias as plain DTS."""
    assert not (Quality('dtshd') == 'DTS-HD DTS-HD')


def test_parse_movie_distinct_dts_labels():
    """Only Patch 1 leaves a DTS marker after normalizing distinct DTS labels."""
    movie = ParserGuessit().parse_movie('The.Matrix.1999.1080p.DTS.DTS-X')
    assert movie.quality.clean_text == '    dts:x'


@pytest.fixture
def config():
    return """
    tasks:
      seed_gap:
        mock:
          - {title: 'Backfill Difference Show S01E01', url: 'http://example.com/1'}
          - {title: 'Backfill Difference Show S01E28', url: 'http://example.com/28'}
        series:
          - Backfill Difference Show:
              begin: S01E01
              identified_by: ep
        accept_all: true
      backfill_gap:
        series:
          - Backfill Difference Show:
              identified_by: ep
        next_series_episodes:
          backfill: true
    """


class TestNextSeriesBackfill:
    def test_wrapper_limits_large_backfill(self, execute_task, manager):
        """Only Patch 1 omits a 26-episode gap while emitting the next episode."""
        execute_task('seed_gap')
        task = Task(manager, 'backfill_gap', config=manager.config['tasks']['backfill_gap'])
        task.max_reruns = 0
        task.lock_reruns()
        task.disable_phase('filter')
        task.disable_phase('output')
        task.execute()
        assert [entry['title'] for entry in task.entries] == ['Backfill Difference Show S01E29']
