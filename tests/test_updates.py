"""Testy sprawdzania aktualizacji (bez sieci: odpowiedź GitHuba jest podstawiona)."""

import io
import json
import os
import threading
import unittest
import urllib.error
from unittest import mock

from retrohubby import i18n, updates


def fake_opener(payload=None, error=None):
    def opener(request, timeout):
        assert request.full_url.startswith("https://api.github.com/repos/SmileyyPK/")
        if error is not None:
            raise error
        return io.BytesIO(json.dumps(payload).encode("utf-8"))
    return opener


def release(tag="v9.0.0", assets=()):
    return {"tag_name": tag, "html_url": "https://github.com/SmileyyPK/X/releases/tag/" + tag,
            "body": "Nowości", "assets": [{"name": n, "browser_download_url": "https://dl/" + n} for n in assets]}


class VersionTest(unittest.TestCase):
    def test_is_newer(self):
        cases = [("v1.2.0", "1.1.0", True), ("1.10.0", "1.9.9", True), ("v2", "1.9", True),
                 ("1.1.0", "1.1.0", False), ("v1.1", "1.1.0", False), ("1.0.9", "1.1.0", False),
                 ("", "1.0.0", False), ("nightly", "1.0.0", False)]
        for latest, current, expected in cases:
            with self.subTest(latest=latest, current=current):
                self.assertIs(updates.is_newer(latest, current), expected)

    def test_asset_name_per_system(self):
        self.assertEqual(updates.asset_name("App", "win32"), "App-Windows.exe")
        self.assertEqual(updates.asset_name("App", "darwin", "arm64"), "App-macOS-AppleSilicon.zip")


class CheckTest(unittest.TestCase):
    def test_newer_release_points_to_file_for_this_system(self):
        wanted = updates.asset_name("App")
        found = updates.check("X", "App", "1.0.0", opener=fake_opener(release(assets=[wanted, "inny.zip"])))
        self.assertEqual(found.version, "9.0.0")
        self.assertEqual(found.download_url, "https://dl/" + wanted)
        self.assertEqual(found.notes, "Nowości")

    def test_missing_asset_falls_back_to_release_page(self):
        found = updates.check("X", "App", "1.0.0", opener=fake_opener(release()))
        self.assertEqual(found.download_url, found.page_url)

    def test_up_to_date_returns_none(self):
        self.assertIsNone(updates.check("X", "App", "9.0.0", opener=fake_opener(release())))

    def test_errors_are_readable(self):
        cases = [("en", urllib.error.URLError("offline"), "internet"),
                 ("en", urllib.error.HTTPError("u", 404, "nf", {}, None), "no releases"),
                 ("en", urllib.error.HTTPError("u", 403, "rl", {}, None), "limiting"),
                 ("pl", urllib.error.HTTPError("u", 404, "nf", {}, None), "wydania"),
                 ("pl", urllib.error.HTTPError("u", 403, "rl", {}, None), "ograniczył")]
        try:
            for language, error, text in cases:
                i18n.set_language(language)
                with self.subTest(text=text), self.assertRaisesRegex(updates.UpdateError, text):
                    updates.check("X", "App", "1.0.0", opener=fake_opener(error=error), tag_lookup=lambda repo: "")
        finally:
            i18n.set_language("en")

    def test_rate_limit_reads_version_from_release_page(self):
        limited = fake_opener(error=urllib.error.HTTPError("u", 403, "rl", {}, None))
        found = updates.check("Hub", "App", "1.0.0", opener=limited, tag_lookup=lambda repo: "v1.1.1")
        self.assertEqual(found.version, "1.1.1")
        self.assertEqual(found.download_url, "https://github.com/SmileyyPK/Hub/releases/download/v1.1.1/"
                         + updates.asset_name("App"))
        self.assertIsNone(updates.check("Hub", "App", "1.1.1", opener=limited, tag_lookup=lambda repo: "v1.1.1"))

    def test_background_check_reports_result_and_never_raises(self):
        results, done = [], threading.Event()

        def on_result(found, error):
            results.append((found, error))
            done.set()

        updates.check_in_background("X", "App", "1.0.0", on_result, opener=fake_opener(error=RuntimeError("boom")))
        self.assertTrue(done.wait(5))
        self.assertIsNone(results[0][0])
        self.assertIn("RuntimeError", results[0][1])


class AutoCheckTest(unittest.TestCase):
    def test_auto_check_only_in_packaged_app(self):
        with mock.patch.dict(os.environ, {updates.DISABLE_ENV: ""}):
            with mock.patch.object(updates.sys, "frozen", False, create=True):
                self.assertFalse(updates.auto_check_allowed())
            with mock.patch.object(updates.sys, "frozen", True, create=True):
                self.assertTrue(updates.auto_check_allowed())
                os.environ[updates.DISABLE_ENV] = "1"
                self.assertFalse(updates.auto_check_allowed())


if __name__ == "__main__":
    unittest.main()


class RoomUpdateTest(unittest.TestCase):
    """The host screen asks the room to check and to install; GitHub and the installer are fakes."""

    def setUp(self):
        import tempfile
        from pathlib import Path
        from tests.helpers import host, make_room
        self.room, _ = make_room(Path(tempfile.mkdtemp()))
        self.h = host(self.room)
        self.calls = []
        self.answer = (None, None)
        self.room.checker = lambda repo, app, current, done, delay=0: (self.calls.append((repo, app)), done(*self.answer))

    def send(self, **msg):
        from tests.helpers import send
        send(self.room, self.h, **msg)

    def test_manual_check_says_latest_then_offers_the_new_version(self):
        self.send(t='check_updates')
        self.assertEqual(self.calls, [("RetroHubby", "RetroHubby")])
        self.assertIn("latest version", self.h.last()['update']['status'])
        self.send(t='settings', values={'lang': 'pl'})
        self.answer = (None, None)
        self.send(t='check_updates')
        self.assertIn("najnowszą", self.h.last()['update']['status'])
        new = updates.Release(version="9.9.9", page_url="p", download_url="d")
        self.answer = (new, None)
        self.send(t='check_updates')
        self.assertEqual(self.h.last()['update'], {'version': '9.9.9', 'status': ''})

    def test_update_runs_the_installer_only_with_a_release(self):
        ran = []
        self.room.installer = lambda release, open_url, on_status, quit_app, on_failed: (
            ran.append(release.version), on_status("Downloading 10%"))
        self.send(t='update')
        self.assertEqual(ran, [])
        self.answer = (updates.Release(version="9.9.9", page_url="p", download_url="d"), None)
        self.room.check_updates(manual=False)
        self.send(t='update')
        self.assertEqual(ran, ["9.9.9"])
        self.assertEqual(self.h.last()['update']['status'], "Downloading 10%")

    def test_automatic_check_stays_quiet_on_errors(self):
        self.answer = (None, "offline")
        self.room.check_updates(manual=False)
        self.assertEqual(self.h.last()['update'], {'version': None, 'status': ''})
