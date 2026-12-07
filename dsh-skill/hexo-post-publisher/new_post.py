#!/usr/bin/env python3
"""生成 Hexo 文章在内容库中的日期目录、唯一文件名与 abbrlink。

用法：
    python new_post.py --title "标题" [--slug english-slug] [--date YYYY-MM-DD] [--repo DIR]
    python new_post.py --selftest

输出单行 JSON：
    {"date_dir": "...", "filename": "...", "path": "...", "abbrlink": "...", "permalink": null}
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import zlib
from datetime import date, datetime
from pathlib import Path

DEFAULT_REPO = Path("/home/ww/myCode/hexo-posts")
DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _existing_posts(repo: Path) -> list[Path]:
    return sorted(p for p in repo.glob("*/*.md") if DATE_DIR_RE.match(p.parent.name))


def _slug_from_title(title: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", title)
    if words:
        return "-".join(w.lower() for w in words)
    return "post-" + datetime.now().strftime("%H%M%S")


def build_meta(repo: Path, title: str, slug: str | None, day: date) -> dict:
    base_slug = slug or _slug_from_title(title)
    existing = _existing_posts(repo)

    used_names = {p.stem for p in existing}
    final_slug = base_slug
    suffix = 2
    while final_slug in used_names:
        final_slug = f"{base_slug}-{suffix}"
        suffix += 1

    date_dir = day.isoformat()
    filename = f"{final_slug}.md"
    return {
        "date_dir": date_dir,
        "filename": filename,
        "path": f"{date_dir}/{filename}",
        "abbrlink": format(zlib.crc32(title.encode("utf-8")) & 0xFFFFFFFF, "x"),
        # 文章放在 _posts 的子目录里，Hexo 全局 permalink `posts/:title/` 的
        # :title 会带上目录，URL 变成 posts/user-content/<日期>/<slug>/。
        # front-matter 里显式给 permalink 才能拿到干净的 posts/<slug>/。
        "permalink": f"posts/{final_slug}/",
    }


def run_selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        title = "中文标题 Hexo 流程"

        meta = build_meta(repo, title, "hexo-pipeline", date(2026, 12, 7))
        assert meta["path"] == "2026-12-07/hexo-pipeline.md", meta
        assert meta["abbrlink"] == format(zlib.crc32(title.encode()) & 0xFFFFFFFF, "x"), meta
        # 干净地址：permalink 永远是 posts/<slug>/，与热榜文章同形
        assert meta["permalink"] == "posts/hexo-pipeline/", meta

        # 同 slug 再建一次 -> 文件名 -2，permalink 跟着走，不撞车
        (repo / meta["path"]).parent.mkdir(parents=True)
        (repo / meta["path"]).write_text(f"---\ntitle: {title}\n---\n", encoding="utf-8")
        meta2 = build_meta(repo, "另一篇不同标题", "hexo-pipeline", date(2026, 12, 7))
        assert meta2["filename"] == "hexo-pipeline-2.md", meta2
        assert meta2["permalink"] == "posts/hexo-pipeline-2/", meta2

    print("selftest ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title")
    parser.add_argument("--slug")
    parser.add_argument("--date")
    parser.add_argument("--repo", default=os.environ.get("HEXO_POSTS_DIR") or str(DEFAULT_REPO))
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        return run_selftest()

    if not args.title:
        parser.error("--title is required")
    repo = Path(args.repo)
    if not repo.is_dir():
        print(f"内容库不存在: {repo}", file=sys.stderr)
        return 1
    day = date.fromisoformat(args.date) if args.date else datetime.now().date()

    meta = build_meta(repo, args.title, args.slug, day)
    print(json.dumps(meta, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
