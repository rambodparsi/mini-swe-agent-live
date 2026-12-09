"""Shared previews must survive until their final bookmark is deleted.

Patch 1 checks remaining references before removing a file; Patch 2 removes
it unconditionally. Real files make the observable difference explicit.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase

from bookmarks.models import Bookmark, bookmark_deleted
from bookmarks.tests.helpers import BookmarkFactoryMixin


class BookmarkDeletedPreviewTests(TestCase, BookmarkFactoryMixin):
    def setUp(self):
        super().setUp()
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.preview_dir = Path(directory.name)
        override = self.settings(LD_PREVIEW_FOLDER=directory.name)
        override.enable()
        self.addCleanup(override.disable)

    def make_preview(self, name="shared.png"):
        path = self.preview_dir / name
        path.write_bytes(b"shared preview contents")
        return path

    def test_instance_deletion_preserves_shared_preview_until_last_reference(self):
        path = self.make_preview()
        first = self.setup_bookmark(
            url="https://example.com/shared", preview_image_file=path.name
        )
        remaining = self.setup_bookmark(
            url=first.url, preview_image_file=path.name
        )

        first.delete()

        assert Bookmark.objects.filter(pk=remaining.pk).exists()
        assert path.is_file(), "Deleting one reference must not remove a shared preview"
        assert path.read_bytes() == b"shared preview contents"

        remaining.delete()
        assert not path.exists()

    def test_queryset_deletion_preserves_preview_used_outside_queryset(self):
        path = self.make_preview()
        deleted = [
            self.setup_bookmark(preview_image_file=path.name)
            for _ in range(2)
        ]
        remaining = self.setup_bookmark(preview_image_file=path.name)

        Bookmark.objects.filter(pk__in=[item.pk for item in deleted]).delete()

        assert Bookmark.objects.filter(pk=remaining.pk).exists()
        assert path.is_file(), "Bulk deletion must respect surviving preview references"
        assert path.read_bytes() == b"shared preview contents"

    def test_shared_preview_is_preserved_across_owners(self):
        path = self.make_preview()
        first = self.setup_bookmark(preview_image_file=path.name)
        remaining = self.setup_bookmark(
            user=self.setup_user(), preview_image_file=path.name, url=first.url
        )
        assert first.owner_id != remaining.owner_id

        first.delete()

        assert Bookmark.objects.filter(pk=remaining.pk).exists()
        assert path.is_file(), "Another user's bookmark still needs this preview"

    def test_receiver_preserves_file_referenced_by_existing_bookmark(self):
        path = self.make_preview()
        remaining = self.setup_bookmark(preview_image_file=path.name)
        # The deleted instance need not remain in the database when post_delete runs.
        deleted_instance = Bookmark(preview_image_file=path.name)

        bookmark_deleted(
            sender=Bookmark,
            instance=deleted_instance,
            using=remaining._state.db,
        )

        assert path.is_file(), "The receiver must check surviving references"
        assert path.read_bytes() == b"shared preview contents"

    def test_last_reference_is_removed_even_when_other_preview_exists(self):
        path = self.make_preview()
        other_path = self.make_preview("other.png")
        last = self.setup_bookmark(preview_image_file=path.name)
        remaining = self.setup_bookmark(preview_image_file=other_path.name)

        last.delete()

        assert not path.exists()
        assert other_path.read_bytes() == b"shared preview contents"
        assert Bookmark.objects.filter(pk=remaining.pk).exists()
