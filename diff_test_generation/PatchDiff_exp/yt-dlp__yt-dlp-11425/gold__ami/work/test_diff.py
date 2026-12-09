"""Patch 2 propagates SQLite metadata to LinuxChromeCookieDecryptor.__init__.

Patch 1 implements the same constructor and decryption logic, but extraction
omits meta_version, leaving it at zero. These integration tests exercise the
real constructor through extraction, without replacing its implementation.
"""
import hashlib
import sqlite3
from unittest.mock import Mock

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


def extract_cookie(tmp_path, monkeypatch, version, cookie_version):
    host = '.example.com'
    value = 'session-value-\u2603'
    plaintext = value.encode()
    if version >= 24:
        plaintext = hashlib.sha256(host.encode()).digest() + plaintext
    password = b'peanuts' if cookie_version == b'v10' else b'test-keyring-password'
    key = cookies.LinuxChromeCookieDecryptor.derive_key(password)
    encrypted = cookie_version + aes_cbc_encrypt_bytes(plaintext, key, b' ' * 16)

    with sqlite3.connect(str(tmp_path / 'Cookies')) as db:
        db.execute('CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)')
        db.execute('INSERT INTO meta VALUES (?, ?)', ('version', str(version)))
        db.execute('CREATE TABLE cookies (host_key TEXT, name TEXT, value TEXT, '
                   'encrypted_value BLOB, path TEXT, expires_utc INTEGER, is_secure INTEGER)')
        db.execute('INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?)',
                   (host, 'session', '', encrypted, '/', 0, 1))

    instances = []
    original_class = cookies.LinuxChromeCookieDecryptor

    class RecordingLinuxDecryptor(original_class):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            instances.append(self)

    monkeypatch.setattr(cookies.sys, 'platform', 'linux')
    monkeypatch.setattr(cookies, 'LinuxChromeCookieDecryptor', RecordingLinuxDecryptor)
    monkeypatch.setattr(cookies, '_get_chromium_based_browser_settings', lambda browser: {
        'browser_dir': str(tmp_path), 'keyring_name': 'Chrome', 'supports_profiles': True})
    monkeypatch.setattr(cookies, '_get_linux_keyring_password', lambda *args: b'test-keyring-password')
    logger = Mock(spec=['info', 'debug', 'warning', 'error'])
    jar = cookies._extract_chrome_cookies('chrome', None, None, logger)
    assert len(instances) == 1
    return instances[0], list(jar), value


@pytest.mark.parametrize('version', [23, 24, 25])
@pytest.mark.parametrize('cookie_version', [b'v10', b'v11'])
def test_database_version_reaches_linux_constructor(tmp_path, monkeypatch, version, cookie_version):
    decryptor, _, _ = extract_cookie(tmp_path, monkeypatch, version, cookie_version)
    # Patch 1 initializes this to 0; Patch 2 passes the database's version.
    assert decryptor._meta_version == version
    assert decryptor._browser_keyring_name == 'Chrome'
    assert decryptor._cookie_counts[cookie_version.decode()] == 1


@pytest.mark.parametrize('version', [23, 24, 25])
@pytest.mark.parametrize('cookie_version', [b'v10', b'v11'])
def test_initialized_version_controls_hash_removal(tmp_path, monkeypatch, version, cookie_version):
    _, extracted, expected = extract_cookie(tmp_path, monkeypatch, version, cookie_version)
    # Version 23 is a control. For 24+, Patch 1 tries to decode the hash as
    # part of the value, whereas Patch 2 strips it before UTF-8 decoding.
    assert len(extracted) == 1
    assert extracted[0].value == expected
    assert extracted[0].domain == '.example.com'
    assert extracted[0].name == 'session'
