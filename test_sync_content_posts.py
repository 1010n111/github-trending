#!/usr/bin/env python3
"""sync_content_posts.py 的最小测试，无需 pytest：python3 test_sync_content_posts.py"""

import shutil
import tempfile
from pathlib import Path

from sync_content_posts import sync_posts


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def test_copies_only_date_md() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        content, target = root / "content", root / "target"
        _write(content / "2026-12-07" / "a.md", "a")
        _write(content / "2026-12-07" / "b.txt", "b")
        _write(content / "README.md", "readme")
        _write(content / "notes" / "x.md", "x")

        stats = sync_posts(content, target)

        assert stats.added == 1, stats
        assert _files(target) == ["2026-12-07/a.md"], _files(target)


def test_updates_changed_and_keeps_same() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        content, target = root / "content", root / "target"
        _write(content / "2026-12-07" / "a.md", "v1")
        sync_posts(content, target)

        stats = sync_posts(content, target)
        assert (stats.added, stats.updated, stats.deleted) == (0, 0, 0), stats

        _write(content / "2026-12-07" / "a.md", "v2")
        stats = sync_posts(content, target)
        assert stats.updated == 1, stats
        assert (target / "2026-12-07" / "a.md").read_text(encoding="utf-8") == "v2"


def test_deletes_removed_files_and_dirs() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        content, target = root / "content", root / "target"
        _write(content / "2026-12-07" / "a.md", "a")
        _write(content / "2026-12-07" / "b.md", "b")
        sync_posts(content, target)

        (content / "2026-12-07" / "b.md").unlink()
        stats = sync_posts(content, target)
        assert stats.deleted == 1, stats
        assert not (target / "2026-12-07" / "b.md").exists()

        shutil.rmtree(content / "2026-12-07")
        stats = sync_posts(content, target)
        assert stats.deleted == 1, stats
        assert not (target / "2026-12-07").exists()


def test_missing_content_dir_is_warning_not_error() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        stats = sync_posts(root / "nope", root / "target")
        assert (stats.added, stats.updated, stats.deleted) == (0, 0, 0), stats


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok {name}")
    print("all tests passed")
