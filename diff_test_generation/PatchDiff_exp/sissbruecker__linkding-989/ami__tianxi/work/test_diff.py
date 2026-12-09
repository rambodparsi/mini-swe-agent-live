"""Distinguish the deletion-failure diagnostics emitted by bookmark_deleted."""

import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest
from django.test import override_settings

from bookmarks.models import Bookmark, bookmark_deleted


@pytest.mark.parametrize(
    "error_type",
    [PermissionError, FileNotFoundError, OSError],
    ids=["permission-denied", "file-disappeared-after-check", "other-os-error"],
)
def test_bookmark_deleted_reports_preview_file_deletion_failure(error_type):
    """Patch 1 includes 'file' in the error message; Patch 2 does not.

    Both patches swallow removal errors. An existing preview ensures that
    removal is attempted, so its failure reaches the distinguishing log call.
    No database writes or platform-dependent file permissions are needed.
    """
    with TemporaryDirectory() as folder:
        filename = "preview.png"
        filepath = os.path.join(folder, filename)
        with open(filepath, "wb") as preview:
            preview.write(b"preview")
        bookmark = Bookmark(preview_image_file=filename)
        error = error_type("simulated deletion failure")

        with override_settings(LD_PREVIEW_FOLDER=folder):
            with patch("bookmarks.models.os.remove", side_effect=error) as remove:
                with patch("bookmarks.models.logger.error") as log_error:
                    result = bookmark_deleted(sender=Bookmark, instance=bookmark)

        assert result is None
        assert remove.call_count == 1
        assert remove.call_args.args == (filepath,)
        assert os.path.isfile(filepath)
        assert log_error.call_count == 1
        assert log_error.call_args.kwargs == {"exc_info": error}
        assert log_error.call_args.args == (
            f"Failed to delete preview image file: {filepath}",
        )
