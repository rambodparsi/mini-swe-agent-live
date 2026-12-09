"""Regression tests for preview cleanup performed by bookmark_deleted.

Patch 2 preserves previews referenced by surviving bookmarks; Patch 1 removes
those files prematurely. Deleting the final reference should remove the file
under either patch. Real deletes exercise Django's post_delete receiver.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase

from bookmarks.models import Bookmark
from bookmarks.tests.helpers import BookmarkFactoryMixin


class BookmarkPreviewDeletionTests(TestCase, BookmarkFactoryMixin):
    def setUp(self):
        super().setUp()
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.preview_dir = Path(directory.name)
        override = self.settings(LD_PREVIEW_FOLDER=directory.name)
        override.enable()
        self.addCleanup(override.disable)

    def preview(self, name="shared.png"):
        path = self.preview_dir / name
        path.write_bytes(b"preview contents")
        return path

    def test_instance_delete_preserves_shared_preview_until_last_reference(self):
        path = self.preview()
        first = self.setup_bookmark(preview_image_file=path.name)
        survivor = self.setup_bookmark(preview_image_file=path.name)
        first_pk = first.pk

        first.delete()

        assert not Bookmark.objects.filter(pk=first_pk).exists()
        assert Bookmark.objects.filter(pk=survivor.pk).exists()
        # Patch 1 incorrectly removes this still-referenced file.
        assert path.is_file()
        assert path.read_bytes() == b"preview contents"

        survivor.delete()
        assert not path.exists()

    def test_queryset_delete_preserves_preview_used_outside_queryset(self):
        path = self.preview()
        removed = [self.setup_bookmark(preview_image_file=path.name) for _ in range(2)]
        survivor = self.setup_bookmark(preview_image_file=path.name)
        removed_ids = [bookmark.pk for bookmark in removed]

        Bookmark.objects.filter(pk__in=removed_ids).delete()

        assert not Bookmark.objects.filter(pk__in=removed_ids).exists()
        assert Bookmark.objects.filter(pk=survivor.pk).exists()
        assert path.is_file()

    def test_shared_preview_is_preserved_across_owners(self):
        path = self.preview()
        first = self.setup_bookmark(preview_image_file=path.name)
        other_user = self.setup_user()
        survivor = self.setup_bookmark(user=other_user, preview_image_file=path.name)
        assert first.owner_id != survivor.owner_id

        first.delete()

        assert Bookmark.objects.filter(pk=survivor.pk).exists()
        assert path.is_file()

    def test_unreferenced_preview_is_removed_without_touching_other_preview(self):
        path = self.preview("deleted.png")
        other_path = self.preview("retained.png")
        first = self.setup_bookmark(preview_image_file=path.name)
        survivor = self.setup_bookmark(preview_image_file=other_path.name)

        first.delete()

        assert not path.exists()
        assert other_path.read_bytes() == b"preview contents"
        assert Bookmark.objects.filter(pk=survivor.pk).exists()
