import unittest

from heat_downloader.download import fmt_size


class DownloadHelperTests(unittest.TestCase):
    def test_fmt_size_units(self):
        self.assertEqual(fmt_size(512), "512.0 B")
        self.assertEqual(fmt_size(2048), "2.0 KB")
        self.assertTrue(fmt_size(5 * 1024**3).endswith(" GB"))


if __name__ == "__main__":
    unittest.main()
