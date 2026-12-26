import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from heat_downloader.catalog import load_catalog_cache, save_catalog_cache
from heat_downloader.models import Release


class CatalogCacheTests(unittest.TestCase):
    def test_round_trip_and_ttl(self):
        releases = [
            Release(
                version="1.2.2.1",
                title="Anthro Heat - 1.2.2.1",
                date=datetime(2026, 12, 16, 22, 49),
                source="Patreon + Steam",
                kind="Milestone",
                buildid=27456126,
            )
        ]
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "heat_catalog.json"
            save_catalog_cache(releases, path)
            loaded = load_catalog_cache(path)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded[0].version, "1.2.2.1")
            self.assertEqual(loaded[0].buildid, 27456126)

            self.assertIsNone(load_catalog_cache(path, max_age_seconds=0))

            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["saved_at"] = (datetime.now(timezone.utc) - timedelta(hours=8)).isoformat()
            path.write_text(json.dumps(payload), encoding="utf-8")
            self.assertIsNone(load_catalog_cache(path, max_age_seconds=6 * 3600))
            stale = load_catalog_cache(path, max_age_seconds=None)
            self.assertIsNotNone(stale)
            self.assertEqual(stale[0].version, "1.2.2.1")


if __name__ == "__main__":
    unittest.main()
