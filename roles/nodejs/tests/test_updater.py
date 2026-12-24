#!/usr/bin/env python3
"""Exercise the updater's trust decisions without making network requests."""

import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "files/nodejs-update.py"
SPEC = importlib.util.spec_from_file_location("nodejs_update", SOURCE)
UPDATER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UPDATER)


class KeyringTests(unittest.TestCase):
    def setUp(self):
        work = self.enterContext(tempfile.TemporaryDirectory())
        self.state = Path(work)
        self.cached = self.state / "release-keys.kbx"
        self.enterContext(patch.object(UPDATER, "STATE", self.state))

    def test_refreshed_keyring_replaces_cache(self):
        self.cached.write_bytes(b"old")
        with (
            patch.object(UPDATER, "download", side_effect=lambda url, file, **opts: file.write_bytes(b"new")),
            patch.object(UPDATER.subprocess, "check_output", return_value="pub:valid\n"),
        ):
            self.assertEqual(UPDATER.refresh_keyring(), self.cached)
        self.assertEqual(self.cached.read_bytes(), b"new")

    def test_empty_keyring_does_not_replace_cache(self):
        self.cached.write_bytes(b"old")
        with (
            patch.object(UPDATER, "download", side_effect=lambda url, file, **opts: file.touch()),
            patch.object(UPDATER.subprocess, "check_output", return_value=""),
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(UPDATER.refresh_keyring(), self.cached)
        self.assertEqual(self.cached.read_bytes(), b"old")

    def test_refresh_failure_without_cache_stops_install(self):
        with patch.object(UPDATER, "download", side_effect=OSError("unreachable")):
            with self.assertRaisesRegex(ValueError, "no cached keyring exists"):
                UPDATER.refresh_keyring()
        self.assertFalse(self.cached.exists())

    def test_bad_release_signature_is_not_retried_with_an_older_keyring(self):
        settings = {"major": 26, "arch": "x64", "cooldown_days": 3}
        failure = subprocess.CalledProcessError(1, "gpgv")
        with (
            patch.object(UPDATER, "urlopen", return_value=io.StringIO('[{"version": "v26.15.2"}]')),
            patch.object(UPDATER, "refresh_keyring", return_value=self.cached),
            patch.object(UPDATER, "release_digest", side_effect=failure) as verify,
            patch.object(UPDATER, "install") as install,
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                UPDATER.update(settings, "v26.15.1")
        verify.assert_called_once_with("v26.15.2", "node-v26.15.2-linux-x64.tar.xz", self.cached)
        install.assert_not_called()


if __name__ == "__main__":
    unittest.main()
