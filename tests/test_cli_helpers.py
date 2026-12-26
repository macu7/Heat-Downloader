import os
import tempfile
import unittest
from pathlib import Path

from heat_downloader.cli import last_downloaded_version, local_build_status


class LastDownloadTests(unittest.TestCase):
    def test_prefers_recorded_file_when_it_still_exists(self):
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            older = folder / "Anthro Heat 1.9.2 Milestone.7z"
            newer = folder / "Anthro Heat 1.2.2.1.7z"
            older.write_bytes(b"old")
            newer.write_bytes(b"new")
            recorded = {
                "output_dir": str(folder),
                "last_downloaded_version": "1.2.2.1",
                "last_downloaded_file": str(newer),
            }
            self.assertEqual(last_downloaded_version(recorded), "1.2.2.1")

    def test_falls_back_to_newest_mtime_when_recorded_file_is_gone(self):
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            older = folder / "Anthro Heat 1.9.2 Milestone.7z"
            newer = folder / "Anthro Heat 1.2.2.1.7z"
            older.write_bytes(b"old")
            newer.write_bytes(b"new")
            os.utime(older, (1_700_000_000, 1_700_000_000))
            os.utime(newer, (1_800_000_000, 1_800_000_000))
            cfg = {
                "output_dir": str(folder),
                "last_downloaded_version": "1.9.2",
                "last_downloaded_file": str(folder / "missing.7z"),
            }
            self.assertEqual(last_downloaded_version(cfg), "1.2.2.1")


class LocalBuildStatusTests(unittest.TestCase):
    def test_detects_downloaded_and_extracted_builds(self):
        with tempfile.TemporaryDirectory() as raw:
            folder = Path(raw)
            (folder / "Anthro Heat 1.2.2.1.7z").write_bytes(b"archive")
            (folder / "Anthro Heat 1.2.1.2").mkdir()
            self.assertEqual(local_build_status("1.2.2.1", folder), "downloaded")
            self.assertEqual(local_build_status("1.2.1.2", folder), "extracted")
            self.assertIsNone(local_build_status("1.8.2", folder))


if __name__ == "__main__":
    unittest.main()
