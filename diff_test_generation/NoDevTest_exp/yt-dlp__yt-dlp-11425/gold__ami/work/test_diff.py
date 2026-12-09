"""Integration regressions for Chromium database-version-aware decryption."""
import hashlib
import sqlite3
from unittest.mock import Mock

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


@pytest.mark.parametrize('meta_version', [24, 25, 100])
@pytest.mark.parametrize('value', ['session-token', '', 'caf\u00e9-\u2603'])
def test_extract_removes_host_hash(tmp_path, monkeypatch, meta_version, value):
    jar = _extract(tmp_path, monkeypatch, meta_version, value)
    assert len(jar) == 1
    cookie = next(iter(jar))
    assert cookie.name == 'session'
    assert cookie.value == value
    assert cookie.domain == '.example.com'


def test_extract_old_database_preserves_entire_value(tmp_path, monkeypatch):
    value = 'a-long-legacy-value-that-must-not-be-trimmed'
    jar = _extract(tmp_path, monkeypatch, 23, value)
    assert len(jar) == 1
    assert next(iter(jar)).value == value


def _extract(tmp_path, monkeypatch, version, value):
    # Exercise the real database-copy, metadata, decryptor, and cookie-jar paths.
    monkeypatch.setattr(cookies.sys, 'platform', 'linux')
    monkeypatch.setattr(cookies, '_get_chromium_based_browser_settings', lambda _: {
        'browser_dir': str(tmp_path),
        'keyring_name': 'Chrome',
        'supports_profiles': True,
    })
    plaintext = value.encode('utf-8')
    if version >= 24:
        plaintext = hashlib.sha256(b'.example.com').digest() + plaintext
    key = cookies.LinuxChromeCookieDecryptor.derive_key(b'peanuts')
    encrypted = b'v10' + aes_cbc_encrypt_bytes(plaintext, key, b' ' * 16)
    with sqlite3.connect(str(tmp_path / 'Cookies')) as connection:
        connection.execute('CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)')
        connection.execute('INSERT INTO meta VALUES (?, ?)', ('version', str(version)))
        connection.execute('''CREATE TABLE cookies (
            host_key TEXT, name TEXT, value TEXT, encrypted_value BLOB,
            path TEXT, expires_utc INTEGER, is_secure INTEGER)''')
        connection.execute('INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?)',
                           ('.example.com', 'session', '', encrypted, '/', 0, 1))
    logger = Mock(spec=['info', 'debug', 'warning', 'error'])
    return cookies._extract_chrome_cookies('chrome', None, None, logger)
