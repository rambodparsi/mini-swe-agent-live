from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from bookmarks.models import Bookmark


class SharedPreviewDeletionTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        override = self.settings(LD_PREVIEW_FOLDER=folder.name)
        override.enable()
        self.addCleanup(override.disable)
        self.preview = Path(folder.name) / 'shared.png'
        self.preview.write_bytes(b'shared preview contents')
        self.owner = get_user_model().objects.create_user(username='preview-owner')
        self.other_owner = get_user_model().objects.create_user(username='other-preview-owner')

    def bookmark(self, owner=None, url='https://example.com/shared'):
        now = timezone.now()
        return Bookmark.objects.create(
            owner=owner if owner is not None else self.owner,
            url=url,
            preview_image_file=self.preview.name,
            date_added=now,
            date_modified=now,
        )

    def assert_preview_preserved(self, survivor):
        survivor.refresh_from_db()
        assert survivor.preview_image_file == self.preview.name
        assert self.preview.is_file()
        assert self.preview.read_bytes() == b'shared preview contents'

    def test_delete_one_of_two_users_bookmarks_for_same_url(self):
        deleted = self.bookmark()
        survivor = self.bookmark(owner=self.other_owner)
        deleted.delete()
        self.assert_preview_preserved(survivor)
        # Once the last reference is deleted, cleanup should still occur.
        survivor.delete()
        assert not self.preview.exists()

    def test_shared_filename_is_preserved_even_for_different_urls(self):
        deleted = self.bookmark(url='https://example.com/first')
        survivor = self.bookmark(url='https://example.com/second')
        deleted.delete()
        self.assert_preview_preserved(survivor)

    def test_queryset_delete_leaves_preview_for_unselected_bookmark(self):
        first = self.bookmark()
        second = self.bookmark()
        survivor = self.bookmark(owner=self.other_owner)
        Bookmark.objects.filter(pk__in=[first.pk, second.pk]).delete()
        assert not Bookmark.objects.filter(pk__in=[first.pk, second.pk]).exists()
        self.assert_preview_preserved(survivor)

    def test_owner_cascade_preserves_another_owners_preview(self):
        deleted = self.bookmark()
        deleted_pk = deleted.pk
        survivor = self.bookmark(owner=self.other_owner)
        self.owner.delete()
        assert not Bookmark.objects.filter(pk=deleted_pk).exists()
        self.assert_preview_preserved(survivor)
