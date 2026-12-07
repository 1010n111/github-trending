#!/usr/bin/env python3
"""把 hexo-posts 内容库的日期目录镜像进 Hexo 的 _posts 子树。

内容库布局：YYYY-MM-DD/<slug>.md（只同步日期目录下的 .md）
目标布局：  <target>/YYYY-MM-DD/<slug>.md

幂等：逐文件字节比较，内容相同不重写；目标中多余的文件/目录会被删除。
ponytail: 每次全量比较，O(总篇数) 次读取；到瓶颈再加 manifest 或按日期增量。
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class SyncStats:
    added: int = 0
    updated: int = 0
    deleted: int = 0


def _date_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(d for d in root.iterdir() if d.is_dir() and DATE_DIR_RE.match(d.name))


def _md_files(root: Path) -> set[Path]:
    if not root.is_dir():
        return set()
    return {p.relative_to(root) for p in root.rglob("*.md") if p.is_file()}


def sync_posts(content_dir: Path, target_dir: Path) -> SyncStats:
    stats = SyncStats()
    if not content_dir.is_dir():
        print(f"::warning::内容目录不存在: {content_dir}", file=sys.stderr)
        return stats

    target_dir.mkdir(parents=True, exist_ok=True)
    content_dates = {d.name: d for d in _date_dirs(content_dir)}

    for date_name, src_dir in content_dates.items():
        dst_dir = target_dir / date_name
        desired = _md_files(src_dir)

        for rel in sorted(desired):
            src, dst = src_dir / rel, dst_dir / rel
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                stats.added += 1
            elif src.read_bytes() != dst.read_bytes():
                shutil.copyfile(src, dst)
                stats.updated += 1

        for rel in sorted(_md_files(dst_dir) - desired):
            (dst_dir / rel).unlink()
            stats.deleted += 1

        if dst_dir.is_dir():
            for sub in sorted(dst_dir.rglob("*"), reverse=True):
                if sub.is_dir() and not any(sub.iterdir()):
                    sub.rmdir()
            if not any(dst_dir.iterdir()):
                dst_dir.rmdir()

    for dst_dir in sorted(p for p in target_dir.iterdir() if p.is_dir()):
        if dst_dir.name in content_dates:
            continue
        for p in dst_dir.rglob("*"):
            if p.is_file():
                p.unlink()
                stats.deleted += 1
        shutil.rmtree(dst_dir)

    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", default="content", help="内容库克隆目录")
    parser.add_argument(
        "--target",
        default="blog/source/_posts/user-content",
        help="Hexo 文章目标目录",
    )
    args = parser.parse_args(argv)

    stats = sync_posts(Path(args.content), Path(args.target))
    print(f"同步完成：新增 {stats.added}，更新 {stats.updated}，删除 {stats.deleted}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
