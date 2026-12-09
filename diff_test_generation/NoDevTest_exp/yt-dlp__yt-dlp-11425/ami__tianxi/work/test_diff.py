import hashlib
import sqlite3
from unittest.mock import Mock

import pytest

from yt_dlp import cookies
from yt_dlp.aes import aes_cbc_encrypt_bytes


def make_database(tmp_path, monkeypatch, version, encrypted_value=b''):
    database = tmp_path / 'Cookies'
    with sqlite3.connect(database) as connection:
        connection.execute('CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)')
        connection.execute('INSERT INTO meta VALUES (?, ?)', ('version', str(version)))
        connection.execute('''CREATE TABLE cookies (
            host_key TEXT, name TEXT, value TEXT, encrypted_value BLOB,
            path TEXT, expires_utc INTEGER, is_secure INTEGER)''')
        if encrypted_value:
            connection.execute('INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?, ?)',
                               ('.example.com', 'session', '', encrypted_value, '/', 0, 1))
    monkeypatch.setattr(cookies, '_get_chromium_based_browser_settings', lambda browser: {
        'browser_dir': str(tmp_path), 'keyring_name': 'Chrome', 'supports_profiles': True,
    })
    monkeypatch.setattr(cookies, '_find_files', lambda *args: [str(database)])
    return database


@pytest.mark.parametrize('version', [24, 25])
@pytest.mark.parametrize('prefix', [b'H' * 32, hashlib.sha256(b'.example.com').digest()],
                         ids=['ascii-prefix', 'binary-host-hash'])
@pytest.mark.parametrize('cookie_version', [b'v10', b'v11'])
def test_extraction_removes_database_version_hash(tmp_path, monkeypatch, version, prefix, cookie_version):
    logger = Mock(spec=['info', 'debug', 'warning', 'error'])
    key = cookies.LinuxChromeCookieDecryptor.derive_key(b'peanuts')
    monkeypatch.setattr(cookies.sys, 'platform', 'linux')
    # Avoid accessing the host keyring while exercising the real v11 decrypt path.
    monkeypatch.setattr(cookies.LinuxChromeCookieDecryptor, '_v11_key', property(lambda self: key))
    expected = 'session-value-\u00e9'
    plaintext = prefix + expected.encode()
    padding = 16 - len(plaintext) % 16
    plaintext += bytes([padding]) * padding
    encrypted = cookie_version + aes_cbc_encrypt_bytes(plaintext, key, b' ' * 16)
    make_database(tmp_path, monkeypatch, version, encrypted)

    jar = cookies._extract_chrome_cookies('chrome', None, None, logger)

    assert [(cookie.name, cookie.value) for cookie in jar] == [('session', expected)]
    assert all(cookie.secure and cookie.domain == '.example.com' for cookie in jar)


@pytest.mark.parametrize('version', [23, 24, 25])
def test_extraction_forwards_database_metadata(tmp_path, monkeypatch, version):
    logger = Mock(spec=['info', 'debug', 'warning', 'error'])
    make_database(tmp_path, monkeypatch, version)
    decryptor = Mock()
    decryptor._cookie_counts = {'v10': 0, 'other': 0}
    factory = Mock(return_value=decryptor)
    monkeypatch.setattr(cookies, 'get_cookie_decryptor', factory)

    jar = cookies._extract_chrome_cookies('chrome', None, 'BASICTEXT', logger)

    assert len(jar) == 0
    assert factory.call_count == 1
    assert factory.call_args.kwargs == {'keyring': 'BASICTEXT', 'meta_version': version}
