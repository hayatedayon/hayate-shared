"""tools/check_landing_copies.py の検査。python3 -m unittest discover -s tools（標準ライブラリだけ・ネットワークなし）"""
import hashlib
import io
import contextlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_landing_copies as cc  # noqa: E402

sync = cc.load_sync()
LANDING = HERE.parent / "landing"


def make_copy(dest: Path) -> None:
    """元の landing/ から、SOURCE つきの写しを dest に作る（取得元は main のコミットでなくてよい）"""
    for f in sync.copy_files():
        (dest / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LANDING / f, dest / f)
    (dest / sync.SOURCE_NAME).write_text(sync.render_source("0" * 40, dest), encoding="utf-8")


class CheckLandingCopies(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.repo, self.base = cc.REPOS[0]
        self.copy = self.tmp / self.repo / self.base
        make_copy(self.copy)

    def problems(self):
        return cc.check_repo(sync, self.repo, self.base, self.tmp)

    def test_current_copy_has_no_problems(self):
        self.assertEqual(self.problems(), [])

    def test_hand_edited_copy_is_reported(self):
        p = self.copy / "series.py"
        p.write_text(p.read_text(encoding="utf-8") + "\n# 手で足した\n", encoding="utf-8")
        self.assertTrue(any("series.py" in line for line in self.problems()))

    def test_old_copy_is_reported_with_file_name(self):
        p = self.copy / "series.json"
        p.write_text(p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        src = self.copy / sync.SOURCE_NAME
        lines = []
        for line in src.read_text(encoding="utf-8").splitlines():
            if line.endswith("  series.json"):
                line = f"{hashlib.sha256(p.read_bytes()).hexdigest()}  series.json"
            lines.append(line)
        src.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertEqual(self.problems(), ["古い series.json: 元と違う"])

    def test_missing_copy_is_reported(self):
        shutil.rmtree(self.copy)
        self.assertTrue(self.problems()[0].startswith("写しを読めない"))

    def test_main_fails_when_any_repo_is_stale(self):
        for repo, base in cc.REPOS:
            make_copy(self.tmp / repo / base)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cc.main(["--from-dir", str(self.tmp)]), 0)
            (self.tmp / cc.REPOS[-1][0] / cc.REPOS[-1][1] / "sync.py").write_text("x", encoding="utf-8")
            self.assertEqual(cc.main(["--from-dir", str(self.tmp)]), 1)
        self.assertIn(cc.REPOS[-1][0], out.getvalue())


if __name__ == "__main__":
    unittest.main()
