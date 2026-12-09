"""Shared previews must survive until their last bookmark is deleted.

Patch 1 checks remaining filename references; Patch 2 unconditionally removes
an existing preview, leaving surviving bookmarks with a missing file.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from bookmarks.models import Bookmark
from bookmarks.tests.helpers import BookmarkFactoryMixin


class SharedPreviewDeletionTests(TestCase, BookmarkFactoryMixin):
    def setUp(self):
        super().setUp()
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.preview_folder = Path(directory.name)
        settings_override = override_settings(LD_PREVIEW_FOLDER=directory.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

    def make_preview(self, filename="shared-preview.png"):
        path = self.preview_folder / filename
        path.write_bytes(b"preview contents")
        return path

    def test_single_delete_preserves_preview_until_last_reference(self):
        path = self.make_preview()
        first = self.setup_bookmark(
            url="https://example.com/shared", preview_image_file=path.name
        )
        survivor = self.setup_bookmark(
            url=first.url, preview_image_file=path.name
        )
        deleted_pk = first.pk

        first.delete()  # Invokes bookmark_deleted through post_delete.

        assert not Bookmark.objects.filter(pk=deleted_pk).exists()
        assert Bookmark.objects.filter(pk=survivor.pk).exists()
        assert path.is_file(), "A surviving bookmark still needs this preview"
        assert path.read_bytes() == b"preview contents"

        survivor.delete()
        assert not path.exists(), "The final reference must release the preview"

    def test_queryset_delete_preserves_preview_for_other_owner(self):
        path = self.make_preview()
        first = self.setup_bookmark(preview_image_file=path.name)
        second = self.setup_bookmark(preview_image_file=path.name)
        other_owner = get_user_model().objects.create_user(
            username="preview-other-owner", password="test-password"
        )
        survivor = self.setup_bookmark(
            user=other_owner, url=first.url, preview_image_file=path.name
        )

        Bookmark.objects.filter(pk__in=[first.pk, second.pk]).delete()

        assert Bookmark.objects.filter(pk=survivor.pk).exists()
        assert path.is_file(), "Reference checks must include other owners"
        survivor.delete()
        assert not path.exists()

    def test_filename_reference_protects_preview_even_for_different_url(self):
        path = self.make_preview()
        first = self.setup_bookmark(
            url="https://example.com/first", preview_image_file=path.name
        )
        survivor = self.setup_bookmark(
            url="https://example.com/second", preview_image_file=path.name
        )

        first.delete()

        assert Bookmark.objects.filter(pk=survivor.pk).exists()
        assert path.is_file(), "Protection is based on filename, not URL"
        survivor.delete()
        assert not path.exists()
