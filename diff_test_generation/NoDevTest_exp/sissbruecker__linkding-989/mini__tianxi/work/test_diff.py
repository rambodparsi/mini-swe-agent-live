from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.test import TestCase

from bookmarks.models import Bookmark
from bookmarks.tests.helpers import BookmarkFactoryMixin


class SharedPreviewDeletionTests(TestCase, BookmarkFactoryMixin):
    def setUp(self):
        super().setUp()
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        override = self.settings(LD_PREVIEW_FOLDER=directory.name)
        override.enable()
        self.addCleanup(override.disable)
        self.preview = Path(directory.name) / 'shared.png'
        self.preview.write_bytes(b'preview contents')

    def make_bookmark(self, **kwargs):
        kwargs.setdefault('url', 'https://example.com/shared')
        return self.setup_bookmark(preview_image_file=self.preview.name, **kwargs)

    def test_instance_delete_preserves_preview_until_last_reference(self):
        first = self.make_bookmark()
        remaining = self.make_bookmark()

        first.delete()

        assert Bookmark.objects.filter(pk=remaining.pk).exists()
        assert self.preview.is_file()
        assert self.preview.read_bytes() == b'preview contents'

        remaining.delete()
        assert not self.preview.exists()

    def test_bulk_delete_subset_preserves_shared_preview(self):
        first = self.make_bookmark()
        second = self.make_bookmark()
        remaining = self.make_bookmark()

        Bookmark.objects.filter(pk__in=[first.pk, second.pk]).delete()

        assert Bookmark.objects.filter(pk=remaining.pk).exists()
        assert self.preview.is_file()

    def test_user_cascade_preserves_other_users_preview(self):
        first = self.make_bookmark()
        other_user = User.objects.create_user(username='other-preview-owner')
        remaining = self.make_bookmark(user=other_user)

        first.owner.delete()

        assert Bookmark.objects.filter(pk=remaining.pk).exists()
        assert self.preview.is_file()

    def test_filename_reference_protects_preview_even_for_different_url(self):
        first = self.make_bookmark(url='https://example.com/first')
        remaining = self.make_bookmark(url='https://example.org/second')

        first.delete()

        assert Bookmark.objects.filter(pk=remaining.pk).exists()
        assert self.preview.is_file()
