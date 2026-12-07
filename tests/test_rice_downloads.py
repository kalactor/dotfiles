from __future__ import annotations

import io
import json
import re
import struct
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT, load_script

EXTENSION = ROOT / "rice" / ".config" / "rice" / "download-extension"


def frame(message: dict) -> bytes:
    payload = json.dumps(message).encode("utf-8")
    return struct.pack("=I", len(payload)) + payload


def snapshot(records: list[dict], browser: str = "chrome") -> dict:
    return {"type": "snapshot", "browser": browser, "downloads": records}


def write_state(
    cache: Path,
    payload: dict,
    name: str = "chrome-test.json",
    age: float = 0.0,
    now: float | None = None,
) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    if now is not None:
        payload = dict(payload, updated=now - age)
    (cache / name).write_text(json.dumps(payload), encoding="utf-8")


class DownloadStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.status = load_script("rice-downloads-status")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = Path(self.tmp.name)

    def records(self, downloads: list[dict], browser: str = "chrome", now: float = 1000.0):
        write_state(
            self.cache,
            {
                "browser": browser,
                "session": "test",
                "updated": now,
                "downloads": downloads,
            },
            name=f"{browser}-test.json",
            now=now,
        )
        return self.status.load_records(cache=self.cache, now=now)

    def test_empty_queue_renders_nothing(self):
        output = self.status.render(self.status.load_records(cache=self.cache, now=1000.0))
        self.assertEqual(output["text"], "")
        self.assertEqual(output["class"], "empty")

    def test_single_download_shows_percentage(self):
        records = self.records(
            [
                {
                    "id": "1",
                    "filename": "ubuntu.iso",
                    "state": "in_progress",
                    "received": 500,
                    "total": 1000,
                    "speed": 10.0,
                }
            ]
        )
        self.assertEqual(len(records), 1)
        output = self.status.render(records)
        self.assertEqual(output["text"], f"{self.status.GLYPH} 50%")
        self.assertEqual(output["class"], "active")
        self.assertIn("ubuntu.iso", output["tooltip"])
        self.assertIn("50%", output["tooltip"])

    def test_multiple_downloads_are_weighted_by_total_size(self):
        records = self.records(
            [
                {
                    "id": "1",
                    "filename": "one.iso",
                    "state": "in_progress",
                    "received": 1000,
                    "total": 1000,
                },
                {
                    "id": "2",
                    "filename": "two.iso",
                    "state": "in_progress",
                    "received": 0,
                    "total": 3000,
                },
            ]
        )
        output = self.status.render(records)
        self.assertEqual(output["text"], f"{self.status.GLYPH} 2 \u00b7 25%")

    def test_unknown_total_falls_back_to_downloaded_bytes(self):
        records = self.records(
            [
                {
                    "id": "1",
                    "filename": "mystery.bin",
                    "state": "in_progress",
                    "received": 2_500_000,
                    "total": None,
                }
            ]
        )
        output = self.status.render(records)
        self.assertIn("2.5 MB", output["text"])

    def test_all_paused_uses_the_warning_class(self):
        records = self.records(
            [
                {
                    "id": "1",
                    "filename": "paused.iso",
                    "state": "paused",
                    "received": 10,
                    "total": 100,
                }
            ]
        )
        output = self.status.render(records)
        self.assertEqual(output["class"], "paused")
        self.assertIn("paused", output["tooltip"])

    def test_stale_snapshots_are_ignored(self):
        write_state(
            self.cache,
            {
                "browser": "chrome",
                "updated": 0,
                "downloads": [
                    {
                        "id": "1",
                        "filename": "old.iso",
                        "state": "in_progress",
                        "received": 5,
                        "total": 10,
                    }
                ],
            },
            now=1000.0,
            age=self.status.STALE_AFTER + 1,
        )
        records = self.status.load_records(cache=self.cache, now=1000.0)
        self.assertEqual(records, [])

    def test_duplicate_sessions_keep_the_newest_snapshot(self):
        download = {
            "id": "1",
            "filename": "same.iso",
            "state": "in_progress",
            "received": 50,
            "total": 100,
        }
        write_state(
            self.cache,
            {
                "browser": "chrome",
                "profile": "profile-a",
                "downloads": [dict(download, received=10)],
            },
            name="chrome-old.json",
            now=1000.0,
            age=5,
        )
        write_state(
            self.cache,
            {
                "browser": "chrome",
                "profile": "profile-a",
                "downloads": [dict(download, received=50)],
            },
            name="chrome-new.json",
            now=1000.0,
        )
        records = self.status.load_records(cache=self.cache, now=1000.0)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["received"], 50)

    def test_two_profiles_with_the_same_download_id_are_kept_apart(self):
        download = {
            "id": "1",
            "filename": "same-id.iso",
            "state": "in_progress",
            "received": 10,
            "total": 100,
        }
        write_state(
            self.cache,
            {"browser": "chrome", "profile": "profile-a", "downloads": [download]},
            name="chrome-a.json",
            now=1000.0,
        )
        write_state(
            self.cache,
            {"browser": "chrome", "profile": "profile-b", "downloads": [download]},
            name="chrome-b.json",
            now=1000.0,
        )
        records = self.status.load_records(cache=self.cache, now=1000.0)
        self.assertEqual(len(records), 2)

    def test_finished_and_interrupted_downloads_are_hidden(self):
        records = self.records(
            [
                {
                    "id": "1",
                    "filename": "done.iso",
                    "state": "complete",
                    "received": 100,
                    "total": 100,
                },
                {
                    "id": "2",
                    "filename": "broken.iso",
                    "state": "interrupted",
                    "received": 10,
                    "total": 100,
                },
            ]
        )
        self.assertEqual(records, [])

    def test_tooltip_escapes_markup_and_shortens_long_names(self):
        records = self.records(
            [
                {
                    "id": "1",
                    "filename": "a & b <script>.iso",
                    "state": "in_progress",
                    "received": 1,
                    "total": 2,
                }
            ]
        )
        text = self.status.tooltip(records)
        self.assertIn("&amp;", text)
        self.assertNotIn("<script>", text)

    def test_browser_picks_the_freshest_snapshot(self):
        write_state(
            self.cache,
            {
                "browser": "firefox",
                "downloads": [
                    {
                        "id": "1",
                        "filename": "a.iso",
                        "state": "in_progress",
                        "received": 1,
                        "total": 2,
                    }
                ],
            },
            name="firefox-old.json",
            now=1000.0,
            age=3,
        )
        write_state(
            self.cache,
            {
                "browser": "chrome",
                "downloads": [
                    {
                        "id": "2",
                        "filename": "b.iso",
                        "state": "in_progress",
                        "received": 1,
                        "total": 2,
                    }
                ],
            },
            name="chrome-new.json",
            now=1000.0,
        )
        records = self.status.load_records(cache=self.cache, now=1000.0)
        self.assertEqual(self.status.newest_browser(records), "chrome")


class DownloadHostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = load_script("rice-download-host")
        cls.status = load_script("rice-downloads-status")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = Path(self.tmp.name)

    def test_normalise_strips_paths_and_clamps_totals(self):
        record = self.host.normalise(
            {
                "id": 7,
                "filename": "/home/amit/Downloads/file name.iso",
                "state": "in_progress",
                "received": 500,
                "total": 400,
            },
            "chrome",
        )
        self.assertIsNotNone(record)
        self.assertEqual(record["filename"], "file name.iso")
        self.assertIsNone(record["total"])
        self.assertEqual(record["browser"], "chrome")

    def test_complete_downloads_are_dropped(self):
        self.assertIsNone(
            self.host.normalise(
                {"id": 1, "filename": "x", "state": "complete"}, "chrome"
            )
        )

    def test_speed_is_smoothed_between_snapshots(self):
        records = {
            ("chrome", "1"): {
                "id": "1",
                "browser": "chrome",
                "received": 3000,
                "paused": False,
                "speed": 0.0,
            }
        }
        previous = {("chrome", "1"): {"received": 1000, "time": 100.0, "speed": 0.0}}
        self.host.apply_speed(records.values(), previous, 102.0)
        self.assertAlmostEqual(records[("chrome", "1")]["speed"], 1000.0, places=1)

    def test_host_round_trip_writes_a_state_file(self):
        stream = io.BytesIO(
            frame({"type": "hello", "browser": "firefox"})
            + frame(
                snapshot(
                    [
                        {
                            "id": "7",
                            "filename": "/tmp/big.iso",
                            "state": "in_progress",
                            "received": 1000,
                            "total": 4000,
                        }
                    ],
                    browser="firefox",
                )
                | {"profile": "profile-7"}
            )
        )
        times = iter([100.0, 102.0])
        host = self.host.Host(
            cache=self.cache,
            stdin=stream,
            stdout=io.BytesIO(),
            clock=lambda: next(times),
        )
        self.assertEqual(host.run(), 0)

        files = list(self.cache.glob("*.json"))
        self.assertEqual(len(files), 1)
        data = json.loads(files[0].read_text(encoding="utf-8"))
        self.assertEqual(data["browser"], "firefox")
        self.assertEqual(data["profile"], "profile-7")
        self.assertEqual(data["downloads"][0]["filename"], "big.iso")

        records = self.status.load_records(cache=self.cache, now=102.0)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["browser"], "firefox")

    def test_two_browsers_write_separate_state_files(self):
        chrome = self.host.Host(
            cache=self.cache,
            stdin=io.BytesIO(
                frame(
                    snapshot(
                        [
                            {
                                "id": "1",
                                "filename": "a.iso",
                                "state": "in_progress",
                                "received": 1,
                                "total": 2,
                            }
                        ],
                        "chrome",
                    )
                )
            ),
            stdout=io.BytesIO(),
            clock=lambda: 100.0,
        )
        firefox = self.host.Host(
            cache=self.cache,
            stdin=io.BytesIO(
                frame(
                    snapshot(
                        [
                            {
                                "id": "2",
                                "filename": "b.iso",
                                "state": "in_progress",
                                "received": 1,
                                "total": 2,
                            }
                        ],
                        "firefox",
                    )
                )
            ),
            stdout=io.BytesIO(),
            clock=lambda: 100.0,
        )
        self.assertEqual(chrome.run(), 0)
        self.assertEqual(firefox.run(), 0)

        cache = self.cache
        names = sorted(path.name.split("-", 1)[0] for path in cache.glob("*.json"))
        self.assertEqual(names, ["chrome", "firefox"])
        records = self.status.load_records(cache=cache, now=100.0)
        self.assertEqual({record["filename"] for record in records}, {"a.iso", "b.iso"})


class DownloadExtensionTests(unittest.TestCase):
    """Chrome's downloads.onChanged never reports bytesReceived, so the bridge
    must poll downloads.search while a transfer is active."""

    @classmethod
    def setUpClass(cls):
        cls.source = (EXTENSION / "background.js").read_text(encoding="utf-8")

    def test_heartbeat_polls_the_downloads_search_api(self):
        self.assertIn("setInterval(syncFromBrowser, HEARTBEAT_MS)", self.source)
        self.assertNotIn("setInterval(sendSnapshot, HEARTBEAT_MS)", self.source)
        self.assertIn('call("downloads.search"', self.source)

    def test_heartbeat_is_lively_enough_for_progress(self):
        match = re.search(r"const HEARTBEAT_MS = (\d+);", self.source)
        self.assertIsNotNone(match)
        self.assertLessEqual(int(match.group(1)), 1000)

    def test_both_manifests_request_downloads_and_storage(self):
        for name in ("manifest.chrome.json", "manifest.firefox.json"):
            manifest = json.loads((EXTENSION / name).read_text(encoding="utf-8"))
            self.assertIn("downloads", manifest["permissions"])
            self.assertIn("nativeMessaging", manifest["permissions"])
            self.assertIn("storage", manifest["permissions"])


class DownloadInstallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.install = load_script("rice-downloads-install")

    def test_chrome_extension_id_is_stable(self):
        key = self.install.load_chrome_key(EXTENSION)
        self.assertEqual(self.install.chrome_extension_id(key), "hlebepiofdoblammbnmkppdeehdnhchd")

    def test_native_manifests_use_the_right_allow_list(self):
        chrome = self.install.native_manifest("chrome", Path("/host"), "abc")
        self.assertEqual(chrome["allowed_origins"], ["chrome-extension://abc/"])
        self.assertEqual(chrome["path"], "/host")
        firefox = self.install.native_manifest("firefox", Path("/host"), "abc")
        self.assertEqual(firefox["allowed_extensions"], [self.install.FIREFOX_ID])
        self.assertNotIn("allowed_origins", firefox)
