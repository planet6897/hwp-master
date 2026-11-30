"""rhwp Release 정리 도구: python3 -m unittest tests.test_prune_rhwp_releases

네트워크 없이 남길 것·지울 것을 고르는 규칙만 본다.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prune_rhwp_releases as prune  # noqa: E402

RELEASES = [
    {"tagName": "rhwp-0.9.0-aaaaaaa", "createdAt": "2026-11-01T00:00:00Z"},
    {"tagName": "rhwp-0.9.1-ccccccc", "createdAt": "2026-11-03T00:00:00Z"},
    {"tagName": "v0.1.0", "createdAt": "2026-11-04T00:00:00Z"},
    {"tagName": "rhwp-0.9.1-ddddddd", "createdAt": "2026-11-04T00:00:00Z"},
    {"tagName": "rhwp-0.9.0-bbbbbbb", "createdAt": "2026-11-02T00:00:00Z"},
    {"tagName": "rhwp-0.9.1-eeeeeee", "createdAt": "2026-11-05T00:00:00Z"},
]
TAGS = [r["tagName"] for r in RELEASES] + ["rhwp-0.9.0-1111111", "v0.0.9"]


class PruneTest(unittest.TestCase):
    def test_keeps_latest_three(self):
        kept, drop, orphans = prune.plan(RELEASES, TAGS, "rhwp-0.9.1-eeeeeee", 3)
        self.assertEqual(kept, ["rhwp-0.9.1-eeeeeee", "rhwp-0.9.1-ddddddd", "rhwp-0.9.1-ccccccc"])
        self.assertEqual(drop, ["rhwp-0.9.0-bbbbbbb", "rhwp-0.9.0-aaaaaaa"])
        self.assertEqual(orphans, ["rhwp-0.9.0-1111111"])

    def test_never_drops_pinned_or_non_rhwp(self):
        kept, drop, orphans = prune.plan(RELEASES, TAGS, "rhwp-0.9.0-aaaaaaa", 3)
        self.assertIn("rhwp-0.9.0-aaaaaaa", kept)
        self.assertEqual(drop, ["rhwp-0.9.0-bbbbbbb"])
        self.assertFalse(any(t.startswith("v") for t in drop + orphans))

    def test_keeps_recent_within_min_days(self):
        now = prune.dt.datetime(2026, 11, 30, tzinfo=prune.dt.timezone.utc)
        kept, drop, _ = prune.plan(RELEASES, TAGS, "rhwp-0.9.1-eeeeeee", 3, min_days=29, now=now)  # 기준 11-01 00:00: 같은 시각(aaa)은 지운다
        self.assertEqual(kept[3:], ["rhwp-0.9.0-bbbbbbb"])
        self.assertEqual(drop, ["rhwp-0.9.0-aaaaaaa"])

    def test_rejects_zero(self):
        with self.assertRaises(SystemExit):
            prune.plan(RELEASES, TAGS, "rhwp-0.9.1-eeeeeee", 0)


if __name__ == "__main__":
    unittest.main()
