"""Integration tests for the version supplied to LinuxChromeCookieDecryptor.__init__.

The constructor itself is identical in both patches. Patch 1's extraction caller
supplies the database version; Patch 2 leaves it at the default (zero). Therefore
only Patch 1 removes the 32-byte host hash from cookies in databases >= 24.
All checks use assertions; no browser installation or desktop keyring is needed.
"""
import hashlib
import sqlite3
from unittest.mock import MagicMock

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


def extract(tmp_path, monkeypatch, version, cookie_version, value):
    host = '.example.com'
    password = b'peanuts' if cookie_version == b'v10' else b'test-keyring-password'
    cls = cookies.LinuxChromeCookieDecryptor
    key = cls.derive_key(password)
    plaintext = value.encode('utf-8')
    if version >= 24:
        plaintext = hashlib.sha256(host.encode()).digest() + plaintext
    encrypted = cookie_version + aes_cbc_encrypt_bytes(plaintext, key, b' ' * 16)

    with sqlite3.connect(str(tmp_path / 'Cookies')) as db:
        db.execute('CREATE TABLE meta (key TEXT, value TEXT)')
        db.execute('INSERT INTO meta VALUES (?, ?)', ('version', str(version)))
        db.execute('CREATE TABLE cookies (host_key TEXT, name TEXT, value TEXT, '
                   'encrypted_value BLOB, path TEXT, expires_utc INTEGER, is_secure INTEGER)')
        db.execute('INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?)',
                   (host, 'session', '', encrypted, '/', 0, 1))

    instances = []

    def record_constructor(*args, **kwargs):
        # Delegate to the actual specified constructor, not a fake decryptor.
        instance = cls(*args, **kwargs)
        instances.append(instance)
        return instance

    monkeypatch.setattr(cookies.sys, 'platform', 'linux')
    monkeypatch.setattr(cookies, 'LinuxChromeCookieDecryptor', record_constructor)
    monkeypatch.setattr(cookies, '_get_chromium_based_browser_settings', lambda browser: {
        'browser_dir': str(tmp_path), 'keyring_name': 'Chrome', 'supports_profiles': True,
    })
    monkeypatch.setattr(cookies, '_get_linux_keyring_password', lambda *a, **kw: password)
    logger = MagicMock()
    jar = cookies._extract_chrome_cookies('chrome', None, None, logger)
    return instances, list(jar)


@pytest.mark.parametrize('version', [23, 24, 25])
@pytest.mark.parametrize('cookie_version', [b'v10', b'v11'])
def test_linux_constructor_receives_database_version(tmp_path, monkeypatch, version, cookie_version):
    instances, _ = extract(tmp_path, monkeypatch, version, cookie_version, 'USD')
    assert len(instances) == 1
    # Patch 1: actual database version. Patch 2: zero, from omitted argument.
    assert instances[0]._meta_version == version
    assert instances[0]._browser_keyring_name == 'Chrome'


@pytest.mark.parametrize('version', [23, 24, 25])
@pytest.mark.parametrize('cookie_version', [b'v10', b'v11'])
@pytest.mark.parametrize('value', ['USD', 'caf\u00e9-\u2603'])
def test_linux_constructor_version_controls_extracted_value(
        tmp_path, monkeypatch, version, cookie_version, value):
    _, jar = extract(tmp_path, monkeypatch, version, cookie_version, value)
    # >=24: Patch 2 attempts to decode the untrimmed binary hash, losing the
    # cookie (or returning garbage). Patch 1 strips the hash before decoding.
    # <24: both patches preserve the legacy cookie value.
    assert [(cookie.name, cookie.value) for cookie in jar] == [('session', value)]
