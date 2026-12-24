from copy import deepcopy
from datetime import datetime

import pytest

from flexget.components.series.db import Episode, EpisodeRelease, Series
from flexget.task import Task
from flexget.utils.database import Session
from flexget.utils.qualities import Quality


def test_quality__init__removes_repeated_resolution_markers():
    """Patch 1 removes every repeated resolution marker from clean_text."""
    quality = Quality('Example.720p.720p.HDTV')
    assert quality.clean_text == 'Example...'


def test_quality__eq__with_repeated_hdrplus_markers():
    """Patch 1 consumes both HDR prefixes before HDR-plus can be recognized."""
    assert Quality('hdr') == 'hdr10+ hdr10+'


class TestBackfillLimit:
    config = '''
    tasks:
      limited:
        series:
          - Example
        next_series_episodes:
          backfill: yes
        disable: [seen]
    '''

    @pytest.fixture
    def downloaded_episode_four(self, manager):
        with Session() as session:
            series = Series(name='Example', identified_by='ep')
            episode = Episode(
                series=series, identifier='S01E04', season=1, number=4, identified_by='ep'
            )
            release = EpisodeRelease()
            release.episode = episode
            release.quality = Quality('720p')
            release.downloaded = True
            release.proper_count = 0
            release.title = 'Example S01E04'
            release.first_seen = datetime(2020, 1, 1)
            session.add(release)
            session.commit()

    def test_wrapper_limits_backfill_but_keeps_next_episode(self, manager, downloaded_episode_four):
        """Patch 2 caps missing episodes while still emitting the next episode."""
        config = deepcopy(manager.config['tasks']['limited'])
        config['next_series_episodes']['backfill_limit'] = 1
        task = Task(manager, 'limited', config=config)
        task.max_reruns = 0
        task.lock_reruns()
        task.execute()
        assert sorted(entry['title'] for entry in task.all_entries) == [
            'Example S01E01',
            'Example S01E05',
        ]
