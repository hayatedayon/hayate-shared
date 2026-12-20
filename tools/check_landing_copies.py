#!/usr/bin/env python3
"""landing/ の写しを持つ各リポジトリの main の写しが、いまの元と同じかを調べる（週 1 回の検査と手元の確認に使う）。

  python3 tools/check_landing_copies.py                   # 公開リポジトリの main を読む（認証は要らない）
  python3 tools/check_landing_copies.py --from-dir DIR    # DIR/<リポジトリ名>/<写しの置き場> を読む（ネットワークなし）

照合は landing/sync.py の verify（写しが SOURCE のとおりか）と stale（元と同じか）をそのまま使う。
古い写しがあれば、リポジトリ・ファイルごとに出して終了コード 1 で終わる。
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWNER = "hayatedayon"
BRANCH = "main"

# 写しを持つリポジトリと、その中の写しの置き場。写しを持つリポジトリが増えたら、ここに足す。
REPOS = (
    ("hayate-kumihan", "scripts/landing/shared"),
    ("hayate-reader", "scripts/landing/shared"),
    ("hayate-library", "scripts/landing/shared"),
    ("dokusho-ud-fonts", "scripts/landing_shared"),
    ("Portfolio", "scripts/series/shared"),
)


def load_sync():
    spec = importlib.util.spec_from_file_location("landing_sync", ROOT / "landing" / "sync.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fetch_from_github(repo: str, path: str) -> bytes:
    url = f"https://raw.githubusercontent.com/{OWNER}/{repo}/{BRANCH}/{path}"
    with urllib.request.urlopen(url, timeout=30) as res:
        return res.read()


def collect(sync, repo: str, base: str, read, dest: Path) -> None:
    """repo の写し（SOURCE と、SOURCE に載るファイル）を dest に集める。read(相対パス) は中身を返す"""
    source = read(f"{base}/{sync.SOURCE_NAME}")
    (dest / sync.SOURCE_NAME).write_bytes(source)
    _, files = sync.parse_source(source.decode("utf-8"))
    for name in files:
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError(f"SOURCE のファイル名が不正: {name}")
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(read(f"{base}/{name}"))


def check_repo(sync, repo: str, base: str, from_dir: Path | None) -> list[str]:
    """repo の写しの問題を返す（空なら最新）"""
    if from_dir is None:
        def read(rel: str) -> bytes:
            return fetch_from_github(repo, rel)
    else:
        def read(rel: str) -> bytes:
            return (from_dir / repo / rel).read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        try:
            collect(sync, repo, base, read, dest)
        except (OSError, urllib.error.URLError, ValueError) as e:
            return [f"写しを読めない: {e}"]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            bad_verify = sync.verify(dest)
            bad_stale = sync.stale(dest)
        lines = [l for l in out.getvalue().splitlines() if l.startswith(("NG ", "古い "))]
        if (bad_verify or bad_stale) and not lines:
            lines = ["照合が失敗した"]
        return lines


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-dir", type=Path, help="ネットワークの代わりに、このフォルダの下の写しを読む")
    a = ap.parse_args(argv)
    sync = load_sync()
    failed = []
    for repo, base in REPOS:
        problems = check_repo(sync, repo, base, a.from_dir)
        if problems:
            failed.append(repo)
            print(f"古い写し: {repo}（{base}）")
            for p in problems:
                print(f"  {p}")
                print(f"::error title=古い写し::{repo} {base}: {p}")
        else:
            print(f"最新: {repo}（{base}）")
    if failed:
        print(f"\n古い写しがあるリポジトリ: {', '.join(failed)}。各リポジトリで写しを上げる PR を出す")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
