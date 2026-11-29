#!/usr/bin/env python3
"""rhwp 바이너리 Release 를 최근 N 개만 남기고 지운다 (관리자용).

    python3 tools/prune_rhwp_releases.py --dry-run     # 지울 것만 출력
    python3 tools/prune_rhwp_releases.py --keep 3      # 최근 3개와 고정 태그만 남긴다

남기는 것
- 만든 시각(createdAt) 기준 최근 --keep 개의 rhwp-* Release
- skills/hwp-master/rhwp_release.json 이 고정한 태그 (최근 N 개에 들지 않아도 남긴다)

나머지 rhwp-* Release 는 태그와 함께 지우고(gh release delete --cleanup-tag),
Release 없이 남은 rhwp-* 태그도 지운다. hwp-master 자체 버전 태그(v*)는 건드리지 않는다.
rhwp-binaries.yml 이 Release 를 올리고 반영한 뒤 이 도구를 돌린다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from update_rhwp_release import LOCK, TAG_RE, gh  # noqa: E402


def plan(releases: list[dict], tags: list[str], pinned: str, keep: int) -> tuple[list[str], list[str], list[str]]:
    """(남길 Release, 지울 Release, 지울 태그만 남은 것) 을 돌려준다. 순서는 최근 것부터."""
    if keep < 1:
        raise SystemExit("--keep 은 1 이상이어야 합니다.")
    rows = sorted((r for r in releases if TAG_RE.match(r["tagName"])), key=lambda r: r["createdAt"], reverse=True)
    names = [r["tagName"] for r in rows]
    kept = names[:keep] + [t for t in names[keep:] if t == pinned]
    drop = [t for t in names if t not in kept]
    orphans = sorted((t for t in tags if TAG_RE.match(t) and t not in names and t != pinned), reverse=True)
    return kept, drop, orphans


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--keep", type=int, default=3, help="남길 최근 Release 수 (기본 3)")
    ap.add_argument("--dry-run", action="store_true", help="지울 것만 출력")
    args = ap.parse_args(argv)

    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    repo, pinned = lock["repo"], lock["tag"]
    releases = json.loads(gh("release", "list", "--repo", repo, "--limit", "200", "--json", "tagName,createdAt"))
    refs = json.loads(gh("api", f"repos/{repo}/git/matching-refs/tags/rhwp-", "--paginate"))
    tags = [r["ref"].removeprefix("refs/tags/") for r in refs]
    kept, drop, orphans = plan(releases, tags, pinned, args.keep)

    print(f"고정 태그: {pinned}")
    print("남김: " + (", ".join(kept) or "-"))
    print("지울 Release: " + (", ".join(drop) or "-"))
    print("지울 태그(Release 없음): " + (", ".join(orphans) or "-"))
    if args.dry_run:
        return 0
    for tag in drop:
        gh("release", "delete", tag, "--repo", repo, "--yes", "--cleanup-tag")
        print(f"지움: Release {tag}")
    for tag in orphans:
        gh("api", "-X", "DELETE", f"repos/{repo}/git/refs/tags/{tag}")
        print(f"지움: 태그 {tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
