"""landing/ の検査。python3 -m unittest discover -s landing（標準ライブラリだけ）"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import series  # noqa: E402
import sync  # noqa: E402


class SeriesData(unittest.TestCase):
    def setUp(self):
        self._saved = copy.deepcopy(series.DATA)

    def tearDown(self):
        series.DATA.clear()
        series.DATA.update(self._saved)

    def test_shipped_data_has_no_problems(self):
        self.assertEqual(series.problems_in_data(), [])

    def test_pipe_in_line_is_rejected(self):
        series.DATA["items"][0]["line"]["ja"] = "縦書き|リーダー"
        self.assertTrue(any("|" in p for p in series.problems_in_data()))

    def test_long_line_is_rejected(self):
        series.DATA["items"][1]["line"]["en"] = "x" * (series.LIMIT["en"] + 1)
        self.assertTrue(any("上限" in p for p in series.problems_in_data()))

    def test_low_contrast_text_color_is_rejected(self):
        series.DATA["items"][1]["color"]["text"]["light"] = "#ff5b3a"
        self.assertTrue(any("要 4.5:1" in p for p in series.problems_in_data()))

    def test_missing_mark_is_rejected(self):
        series.DATA["items"][2]["mark"] = "marks/none.svg"
        self.assertTrue(any("印" in p for p in series.problems_in_data()))

    def test_mark_color_must_match_the_list(self):
        series.DATA["items"][0]["color"]["deep"] = "#000000"
        self.assertTrue(any("印の色" in p for p in series.problems_in_data()))


class Html(unittest.TestCase):
    def test_nav_marks_current_page_and_keeps_full_name_for_screen_readers(self):
        html = series.nav("reader", "ja", "assets/")
        self.assertEqual(html.count('aria-current="page"'), 1)
        self.assertIn('aria-label="Hayate Reader"', html)
        self.assertIn('class="sn-pre sn-drop"', html)  # 短い名前の製品は、狭い画面で 1 語目を隠す
        self.assertIn('src="assets/series-fonts.svg"', html)

    def test_cards_show_here_instead_of_line_on_current_page(self):
        html = series.cards("library", "en", "../assets/")
        self.assertIn("<small>This page</small>", html)
        self.assertEqual(html.count("<small>"), 4)
        self.assertIn('data-n="4"', html)
        self.assertIn("/en/", html)

    def test_css_has_no_font_family_and_has_both_dark_switches(self):
        self.assertNotIn("font-family", series.CSS)
        self.assertIn("prefers-color-scheme:dark", series.CSS)
        self.assertIn(":root[data-theme=dark]", series.CSS)


class Sync(unittest.TestCase):
    def test_verify_and_stale_follow_the_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "copy"
            for f in sync.copy_files():
                dest = target / f
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((HERE / f).read_bytes())
            (target / "SOURCE").write_text(sync.render_source("0" * 40, HERE), encoding="utf-8")
            self.assertEqual(sync.verify(target), 0)
            self.assertEqual(sync.stale(target), 0)
            (target / "series.json").write_text(json.dumps({"x": 1}), encoding="utf-8")
            self.assertEqual(sync.verify(target), 1)  # 手で変えると落ちる
            self.assertEqual(sync.stale(target), 0)  # 元と同じ写しの記録なので、古くはない
            text = (target / "SOURCE").read_text(encoding="utf-8").replace(sync.sha256(HERE / "series.py"), "0" * 64)
            (target / "SOURCE").write_text(text, encoding="utf-8")
            self.assertEqual(sync.stale(target), 1)  # 元が変わった後の写しは古い


if __name__ == "__main__":
    unittest.main()
