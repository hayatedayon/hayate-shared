"""landing/ の検査。python3 -m unittest discover -s landing（標準ライブラリだけ）"""
import copy
import json
import shutil
import subprocess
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


    def test_broken_values_are_reported_not_raised(self):
        series.DATA["items"][0]["key"] = "Bad Key"
        series.DATA["items"][1]["url"] = "http://example.com/x/"
        series.DATA["items"][2]["color"]["deep"] = "blue"
        del series.DATA["items"][3]["line"]
        problems = series.problems_in_data()
        for word in ("key", "url", "color.deep", "line"):
            self.assertTrue(any(word in p for p in problems), word)

    def test_empty_or_wrong_shape_is_reported(self):
        series.DATA["items"] = "nothing"
        self.assertTrue(series.problems_in_data())
        series.DATA["items"] = [None]
        self.assertTrue(series.problems_in_data())

    def test_svg_allowlist(self):
        head = series.MARK_HEAD
        good = f'{head}<path d="M0 0L1 1Z" fill="#1f4fd6"/></svg>'
        self.assertEqual(series._svg_problems(good), [])
        for bad in (f'{head}<path d="M0 0" fill="#1f4fd6" onload="x()"/></svg>',
                    f'{head}<path d="M0 0" fill="#1f4fd6"><animate attributeName="fill" to="red"/></path></svg>',
                    f'{head}<set attributeName="x" to="1"/></svg>',
                    f'{head}<script>alert(1)</script></svg>',
                    f'{head}<path d="M0 0" fill="url(#a)"/></svg>',
                    f'{head}<path d="M0 0" fill="#1f4fd6" mask="url(#none)"/></svg>'):
            self.assertTrue(series._svg_problems(bad), bad)

    def test_shipped_marks_pass_the_allowlist(self):
        for i in series.DATA["items"]:
            self.assertEqual(series._svg_problems((HERE / i["mark"]).read_text(encoding="utf-8")), [])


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

    def test_attribute_values_are_escaped(self):
        self.assertEqual(series._e('a"b<c'), "a&quot;b&lt;c")
        self.assertNotIn('"x"', series._mark({"key": 'k"x"'}, 'a"/'))

    def test_hover_keeps_the_band_color(self):
        self.assertIn(".sx:hover{border-color:var(--pc);border-left-color:var(--pb)}", series.CSS)
        self.assertIn('.sx:hover{border-color:var(--pc);border-top-color:var(--pb)}', series.CSS)

    def test_css_has_no_font_family_and_has_both_dark_switches(self):
        self.assertNotIn("font-family", series.CSS)
        self.assertIn("prefers-color-scheme:dark", series.CSS)
        self.assertIn(":root[data-theme=dark]", series.CSS)


class Site(unittest.TestCase):
    def make_site(self, root: Path, with_css: bool = True) -> Path:
        site = root / "site"
        (site / "en").mkdir(parents=True)
        (site / "assets").mkdir()
        for i in series.DATA["items"]:
            shutil.copy(HERE / i["mark"], site / "assets" / f'series-{i["key"]}.svg')
        css = f"<style>{series.CSS}</style>" if with_css else ""
        (site / "index.html").write_text(f"{css}{series.nav('reader', 'ja', 'assets/')}{series.cards('reader', 'ja', 'assets/')}", encoding="utf-8")
        (site / "en" / "index.html").write_text(f"{css}{series.nav('reader', 'en', '../assets/')}{series.cards('reader', 'en', '../assets/')}", encoding="utf-8")
        return site

    def test_site_with_current_html_css_and_marks_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(series.problems_in_site(self.make_site(Path(tmp)), "reader", "assets/"), [])

    def test_site_without_current_css_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = self.make_site(Path(tmp), with_css=False)
            self.assertTrue(any("CSS" in p for p in series.problems_in_site(site, "reader", "assets/")))
            css = Path(tmp) / "site.css"
            css.write_text(series.CSS, encoding="utf-8")
            self.assertEqual(series.problems_in_site(site, "reader", "assets/", (css,)), [])
            css.write_text(series.CSS.replace("4px", "5px").replace(".sicon{", ".sicon{x:1;"), encoding="utf-8")
            self.assertTrue(series.problems_in_site(site, "reader", "assets/", (css,)))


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

    def make_copy(self, tmp: str) -> Path:
        target = Path(tmp) / "copy"
        for f in sync.copy_files():
            dest = target / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((HERE / f).read_bytes())
        (target / "SOURCE").write_text(sync.render_source("a" * 40, target), encoding="utf-8")
        return target

    def test_verify_requires_the_source_lines_and_a_valid_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = self.make_copy(tmp)
            self.assertEqual(sync.verify(target), 0)
            text = (target / "SOURCE").read_text(encoding="utf-8")
            for name in ("series.py", "series.json", "sync.py", "marks/reader.svg"):
                lines = [l for l in text.splitlines() if not l.endswith("  " + name)]
                (target / "SOURCE").write_text("\n".join(lines) + "\n", encoding="utf-8")
                self.assertEqual(sync.verify(target), 1, name)  # 行を消して手で変えても OK にならない
            for old, new in (("commit: " + "a" * 40, "commit: abc"), ("commit: " + "a" * 40, "commit: " + "A" * 40),
                             (sync.REPO_URL, "https://example.com/x")):
                (target / "SOURCE").write_text(text.replace(old, new, 1), encoding="utf-8")
                self.assertEqual(sync.verify(target), 1, new)

    def test_stale_without_source_is_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(sync.stale(Path(tmp)), 1)

    def test_put_copies_from_the_commit_and_refuses_unmerged_commits(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            shutil.copytree(HERE, repo / "landing", ignore=shutil.ignore_patterns("__pycache__"))
            git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run([*git, "add", "-A"], check=True)
            subprocess.run([*git, "commit", "-q", "-m", "x"], check=True)
            head = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            subprocess.run([*git, "update-ref", "refs/remotes/origin/main", head], check=True)
            tool = repo / "landing" / "sync.py"
            out = Path(tmp) / "out"
            run = lambda *a: subprocess.run([sys.executable, str(tool), *a], capture_output=True, text=True)
            self.assertEqual(run("put", str(out)).returncode, 0)
            self.assertIn(head, (out / "SOURCE").read_text(encoding="utf-8"))
            self.assertEqual(sync.verify(out), 0)
            (repo / "landing" / "series.json").write_text("{}\n", encoding="utf-8")
            self.assertEqual(run("put", str(Path(tmp) / "out2")).returncode, 1)  # 未コミットの変更があれば止まる
            subprocess.run([*git, "commit", "-qam", "y"], check=True)
            self.assertEqual(run("put", str(Path(tmp) / "out3")).returncode, 1)  # origin/main に無いコミットは止まる


if __name__ == "__main__":
    unittest.main()
