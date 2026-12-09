"""Regression tests for bookmark preview deletion diagnostics.

Patch 1 emits 'Failed to delete preview image: ...'; Patch 2 emits
'Failed to delete preview image file: ...'. These tests require Patch 1's
message while also checking that removal failures are caught and attached
as exception information. The handler is called directly, so no database
or unrelated deletion receivers are involved.
"""

import os
from unittest.mock import call, patch

import pytest
from django.test import override_settings

from bookmarks.models import Bookmark, bookmark_deleted


@pytest.mark.parametrize(
    'error_type', [PermissionError, FileNotFoundError, RuntimeError]
)
def test_bookmark_deleted_preserves_preview_failure_diagnostic(error_type):
    folder = '/test-preview-images'
    filename = 'preview-123.png'
    filepath = os.path.join(folder, filename)
    bookmark = Bookmark(preview_image_file=filename)
    error = error_type('simulated removal failure')

    with override_settings(LD_PREVIEW_FOLDER=folder):
        with patch('bookmarks.models.os.path.isfile', return_value=True) as isfile, \
             patch('bookmarks.models.os.remove', side_effect=error) as remove, \
             patch('bookmarks.models.logger.error') as log_error:
            result = bookmark_deleted(sender=Bookmark, instance=bookmark)

    assert result is None
    assert isfile.call_args_list == [call(filepath)]
    assert remove.call_args_list == [call(filepath)]
    assert log_error.call_args_list == [
        call(f'Failed to delete preview image: {filepath}', exc_info=error)
    ]
