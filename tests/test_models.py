import unittest
from datetime import datetime

from heat_downloader.models import (
    Release,
    archive_version_candidates,
    detect_kind,
    extract_raw_version,
    extract_version,
    merge_releases,
    normalize_version,
)


class VersionParsingTests(unittest.TestCase):
    def test_hotfix_suffix_maps_to_archive_version(self):
        self.assertEqual(extract_raw_version("Anthro Heat - Hotfix 1.2.0.2h2"), "1.2.0.2")
        self.assertEqual(extract_version("Anthro Heat - 1.2.0.2h"), "1.2.0.2")
        self.assertEqual(normalize_version("1.2.0.2h2"), "1.2.0.2")

    def test_patreon_prefix_normalization(self):
        self.assertEqual(extract_version("1.1.7.0"), "1.7.0")
        self.assertEqual(normalize_version("0.1.6.2"), "1.6.2")

    def test_archive_candidates_keep_hotfix_numeric_form(self):
        self.assertEqual(
            archive_version_candidates("1.2.0.2h2"),
            ("1.2.0.2", "2.0.2"),
        )

    def test_detect_kind_from_hotfix_suffix(self):
        self.assertEqual(detect_kind("Anthro Heat - 1.2.0.2h"), "Fix")
        self.assertEqual(detect_kind("Anthro Heat - Hotfix 1.2.0.2h2"), "Fix")
        self.assertEqual(detect_kind("Anthro Heat 1.7.0 Test"), "Test")


class MergeReleaseTests(unittest.TestCase):
    def test_merge_prefers_patreon_title_and_combines_sources(self):
        merged = merge_releases(
            [
                Release(
                    version="1.2.2.1",
                    title="Patreon 1.2.2.1",
                    date=datetime(2026, 12, 16, 12, 0),
                    source="Patreon",
                    kind="Milestone",
                )
            ],
            [
                Release(
                    version="1.2.2.1",
                    title="Steam 1.2.2.1",
                    date=datetime(2026, 12, 16, 22, 49),
                    source="Steam",
                    kind="Unknown",
                    buildid=27456126,
                )
            ],
        )
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0].title, "Patreon 1.2.2.1")
        self.assertEqual(merged[0].source, "Patreon + Steam")
        self.assertEqual(merged[0].buildid, 27456126)
        self.assertEqual(merged[0].kind, "Milestone")


if __name__ == "__main__":
    unittest.main()
