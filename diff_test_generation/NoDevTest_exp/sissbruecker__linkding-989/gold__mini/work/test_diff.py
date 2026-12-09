import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from bookmarks.models import Bookmark


@pytest.mark.django_db
@pytest.mark.parametrize('delete_mode', ['instance', 'queryset', 'owner_cascade'])
@pytest.mark.parametrize('same_url', [True, False])
def test_shared_preview_survives_until_last_reference_is_deleted(
    settings, tmp_path, delete_mode, same_url
):
    settings.LD_PREVIEW_FOLDER = str(tmp_path)
    preview = tmp_path / 'shared-preview.png'
    preview.write_bytes(b'shared preview contents')
    user_model = get_user_model()
    first_owner = user_model.objects.create_user(username='first-owner')
    second_owner = user_model.objects.create_user(username='second-owner')
    now = timezone.now()
    first = Bookmark.objects.create(
        owner=first_owner, url='https://example.com/first',
        date_added=now, date_modified=now,
        preview_image_file=preview.name,
    )
    remaining = Bookmark.objects.create(
        owner=second_owner,
        url='https://example.com/first' if same_url else 'https://example.com/second',
        date_added=now, date_modified=now,
        preview_image_file=preview.name,
    )
    first_pk = first.pk

    if delete_mode == 'instance':
        first.delete()
    elif delete_mode == 'queryset':
        Bookmark.objects.filter(pk=first_pk).delete()
    else:
        first_owner.delete()

    assert not Bookmark.objects.filter(pk=first_pk).exists()
    assert Bookmark.objects.filter(pk=remaining.pk).exists()
    assert preview.is_file(), 'A surviving bookmark still references this preview'
    assert preview.read_bytes() == b'shared preview contents'

    remaining.delete()
    assert not preview.exists(), 'The last reference was deleted'


@pytest.mark.django_db
def test_unshared_preview_is_deleted(settings, tmp_path):
    settings.LD_PREVIEW_FOLDER = str(tmp_path)
    preview = tmp_path / 'unshared-preview.png'
    preview.write_bytes(b'unshared')
    owner = get_user_model().objects.create_user(username='sole-owner')
    now = timezone.now()
    bookmark = Bookmark.objects.create(
        owner=owner, url='https://example.com/',
        date_added=now, date_modified=now,
        preview_image_file=preview.name,
    )
    bookmark.delete()
    assert not preview.exists()
