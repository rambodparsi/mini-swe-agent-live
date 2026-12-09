import os
from unittest.mock import patch

import pytest
from django.db.models.signals import post_delete

from bookmarks.models import Bookmark, bookmark_deleted


@pytest.mark.parametrize('via_signal', [False, True], ids=['direct', 'post_delete'])
@pytest.mark.parametrize('error_type', [PermissionError, OSError], ids=['permission', 'os_error'])
def test_preview_cleanup_failure_log(settings, tmp_path, via_signal, error_type):
    settings.LD_PREVIEW_FOLDER = str(tmp_path)
    image = tmp_path / 'preview.jpg'
    image.write_bytes(b'preview image')
    bookmark = Bookmark(preview_image_file=image.name)
    error = error_type('simulated deletion failure')

    with patch('bookmarks.models.os.remove', side_effect=error) as remove, patch(
        'bookmarks.models.logger.error'
    ) as log_error:
        if via_signal:
            post_delete.send(sender=Bookmark, instance=bookmark, using='default')
        else:
            bookmark_deleted(sender=Bookmark, instance=bookmark)

        remove.assert_called_once_with(os.fspath(image))
        log_error.assert_called_once_with(
            f'Failed to delete preview image: {image}', exc_info=error
        )

    assert image.read_bytes() == b'preview image'
