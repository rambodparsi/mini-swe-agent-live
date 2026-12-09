from unittest.mock import patch

import pytest
from django.db.models.signals import post_delete

from bookmarks import models


@pytest.mark.parametrize('via_signal', [False, True], ids=['direct', 'signal'])
@pytest.mark.parametrize('error_type', [PermissionError, OSError, RuntimeError])
def test_preview_removal_failure_log(settings, tmp_path, via_signal, error_type):
    settings.LD_PREVIEW_FOLDER = str(tmp_path)
    preview = tmp_path / 'preview.png'
    preview.write_bytes(b'preview data')
    bookmark = models.Bookmark(preview_image_file=preview.name)
    error = error_type('simulated removal failure')

    with patch.object(models.os, 'remove', side_effect=error) as remove:
        with patch.object(models.logger, 'error') as log_error:
            if via_signal:
                post_delete.send(sender=models.Bookmark, instance=bookmark)
            else:
                models.bookmark_deleted(sender=models.Bookmark, instance=bookmark)

    remove.assert_called_once_with(str(preview))
    assert preview.exists()
    assert log_error.call_count == 1
    assert log_error.call_args.kwargs == {'exc_info': error}
    assert log_error.call_args.args == (f'Failed to delete preview image file: {preview}',)
