#!/usr/bin/env python3
"""Hayate シリーズの並び（ページの上の行き来と、ページの最後のカード）を、series.json から組む。

標準ライブラリだけで動く。紹介ページを作る側は、この .py と series.json と marks/ の写しを持ち、
nav() と cards() の HTML と CSS を呼んで、自分のページに差し込む。

  python3 series.py --check                 # 一覧そのものの検査
  python3 series.py --check --logos <フォルダ> # 加えて、印と色がロゴの元（dist/ と colors.json）と同じことの検査

字体はここでは決めない。名前と説明は、ページの字体をそのまま引き継ぐ。
CSS が使うページ側の変数は --card（カードの地）・--ink（文字）・--muted（弱い文字）・--rule（罫）・--strong（強い罫）。
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "series.json").read_text(encoding="utf-8"))
LANGS = ("ja", "en")
LIMIT = {"ja": 40, "en": 70}  # 一行の説明の長さの上限（字）
MIN_CONTRAST = 4.5            # 本文の大きさの文字に求める比
# 印はロゴの元の dist/<ロゴ>.svg の中の、印の部分（<g transform="scale(0.117188)">）を取り出して 1024 角の SVG にしたもの
MARK_RE = re.compile(r'<g transform="scale\(0\.117188\)">(.*?)</g>', re.S)
MARK_HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
COLOR_RE = re.compile(r'#[0-9a-fA-F]{6}\b')


def files() -> list[str]:
    """写しに入れるファイル（このフォルダからの相対パス）。並びは決まっている"""
    marks = sorted(f"marks/{p.name}" for p in (HERE / "marks").glob("*.svg"))
    return ["series.json", "series.py", "sync.py"] + marks


BASE_CSS = """
.sicon{width:22px;height:22px;margin-right:.5rem;flex:none}
.series ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:0 .25rem}
.series a{display:inline-flex;align-items:center;min-height:2.75rem;padding:.4rem .8rem;color:var(--muted);text-decoration:none;font-size:.92rem;line-height:1.4;border-bottom:3px solid transparent}
.series .sn-w{color:var(--pc)}
.series a:hover{color:var(--ink);border-bottom-color:color-mix(in srgb,var(--pc) 45%,transparent)}
.series a[aria-current]{color:var(--ink);font-weight:700;border-bottom-color:var(--pc)}
.series a:focus-visible,.sx:focus-visible{outline-color:var(--pc)}
.sxs{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:1fr;gap:1.25rem}
.sxs>li{display:flex}
.sx{flex:1;display:flex;align-items:center;gap:1rem;border:1px solid var(--rule);border-left:3px solid var(--pb);background:var(--card);padding:1.1rem 1.25rem;text-decoration:none;color:var(--ink);min-height:5.5rem}
.sx:hover{border-color:var(--pc)}
.sx[aria-current]{border-color:var(--strong);border-left-color:var(--pb)}
.sx .sicon{width:40px;height:40px;margin:0}
.sx-t{display:flex;flex-direction:column;min-width:0}
.sx-t strong{font-size:1.05rem;line-height:1.6}
.sx-t strong .sn-w{color:var(--pc)}
.sx-t small{color:var(--muted);font-size:.82rem;line-height:1.6;text-wrap:balance;word-break:auto-phrase}
@media (min-width:64rem){.sxs[data-n="4"]{grid-template-columns:repeat(4,minmax(0,1fr))}
.sxs[data-n="4"] .sx{flex-direction:column;align-items:flex-start;gap:.75rem;border-left:1px solid var(--rule);border-top:3px solid var(--pb)}
.sxs[data-n="4"] .sx:hover{border-color:var(--pc)}
.sxs[data-n="4"] .sx[aria-current]{border-color:var(--strong);border-top-color:var(--pb)}}
@media (max-width:40rem){.sxs{grid-template-columns:minmax(0,1fr)}.series a{padding:.4rem .6rem;font-size:.88rem}.series .sn-drop{display:none}}
"""


def color_css() -> str:
    """製品ごとの色の変数。--pc は文字・ホバーの枠・フォーカスの色（明暗で替わる）、--pb は帯の色（印の淡い色）。
    暗い画面は、ほかの紹介ページと同じ 2 通り（prefers-color-scheme と data-theme）で替える"""
    items = DATA["items"]
    light = "".join(f'.p-{i["key"]}{{--pc:{i["color"]["text"]["light"]};--pb:{i["color"]["bright"]}}}\n' for i in items)
    media = "".join(f':root:not([data-theme=light]) .p-{i["key"]}{{--pc:{i["color"]["text"]["dark"]}}}' for i in items)
    attr = "".join(f':root[data-theme=dark] .p-{i["key"]}{{--pc:{i["color"]["text"]["dark"]}}}' for i in items)
    return f"{light}@media (prefers-color-scheme:dark){{{media}}}\n{attr}\n"


CSS = BASE_CSS + color_css()


def _url(item: dict, lang: str) -> str:
    return item["url"] + ("" if lang == "ja" else "en/")


def _mark(item: dict, asset: str) -> str:
    return f'<img class="sicon" src="{asset}series-{item["key"]}.svg" width="22" height="22" alt="">'


def _name(item: dict, lang: str, droppable: bool = False) -> str:
    """名前をロゴと同じ 2 つの語に分ける。1 語目は文字の色のまま、2 語目（sn-w）は製品の色。
    droppable なら、狭い画面で 1 語目を出さない製品（short）の 1 語目に sn-drop を付ける。
    行き来の <a> は flex なので、2 つの語を 1 つの <span class="sn"> に包まないと、語の間の空白が消える"""
    first, second = item["name"][lang]
    cls = "sn-pre sn-drop" if droppable and item.get("short") else "sn-pre"
    return f'<span class="sn"><span class="{cls}">{html.escape(first)}</span><span class="sn-w">{html.escape(second)}</span></span>'


def full_name(item: dict, lang: str) -> str:
    return "".join(item["name"][lang])


def nav(current: str, lang: str, asset: str) -> str:
    """ページの上の行き来。asset は、印の SVG（series-<key>.svg）を置いた場所（末尾に /）。
    狭い画面で 1 語目を隠しても読み上げには正式な名前が出るように、aria-label に書く"""
    li = "".join(
        f'<li><a class="p-{i["key"]}" href="{_url(i, lang)}" aria-label="{html.escape(full_name(i, lang))}"'
        + (' aria-current="page"' if i["key"] == current else "")
        + f'>{_mark(i, asset)}{_name(i, lang, droppable=True)}</a></li>'
        for i in DATA["items"])
    return f'<nav class="series" aria-label="{html.escape(DATA["label"][lang])}"><ul>{li}</ul></nav>'


def cards(current: str, lang: str, asset: str) -> str:
    """ページの最後のカード。今のページには説明の代わりに「このページ」と出す"""
    li = "".join(
        f'<li><a class="sx p-{i["key"]}" href="{_url(i, lang)}"' + (' aria-current="page"' if i["key"] == current else "")
        + f'>{_mark(i, asset)}<span class="sx-t"><strong>{_name(i, lang)}</strong>'
        f'<small>{html.escape(DATA["here"][lang] if i["key"] == current else i["line"][lang])}</small></span></a></li>'
        for i in DATA["items"])
    return f'<ul class="sxs" data-n="{len(DATA["items"])}">{li}</ul>'


def digest() -> str:
    h = hashlib.sha256()
    for f in files():
        h.update(f.encode() + b"\0" + (HERE / f).read_bytes() + b"\0")
    return h.hexdigest()


def _lum(c: str) -> float:
    c = c.lstrip("#")

    def f(v: str) -> float:
        x = int(v, 16) / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0:2]) + 0.7152 * f(c[2:4]) + 0.0722 * f(c[4:6])


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def contrast_table(surfaces: dict | None = None) -> list[tuple]:
    """文字に使う色と、地（カード・ページ・帯）のコントラスト比。surfaces を渡さなければ series.json のもの。
    地の色の元は各ページの CSS なので、ページを作る側は、自分の CSS の値を surfaces に渡して確かめる"""
    s = surfaces or DATA["surfaces"]
    return [(i["key"], mode, name, i["color"]["text"][mode], bg, contrast(i["color"]["text"][mode], bg))
            for i in DATA["items"] for mode in ("light", "dark") for name, bg in s[mode].items()]


def problems_in_data(surfaces: dict | None = None) -> list[str]:
    """series.json だけで分かる問題。説明の長さと文字、印のファイル、印と一覧の色の一致、文字の色のコントラスト比"""
    out: list[str] = []
    keys = [i["key"] for i in DATA["items"]]
    if len(set(keys)) != len(keys):
        out.append("key が重なっている")
    for i in DATA["items"]:
        for lang in LANGS:
            line = i["line"][lang]
            if "|" in line or "<" in line or "\n" in line:
                out.append(f'{i["key"]}.{lang}: 説明に |・タグ・改行がある')
            if not line.strip():
                out.append(f'{i["key"]}.{lang}: 説明が空')
            if len(line) > LIMIT[lang]:
                out.append(f'{i["key"]}.{lang}: 説明が {len(line)} 字（上限 {LIMIT[lang]}）')
            if len(i["name"][lang]) != 2:
                out.append(f'{i["key"]}.{lang}: 名前が 2 語に分かれていない')
        mark = HERE / i["mark"]
        if not mark.exists():
            out.append(f'{i["key"]}: 印 {i["mark"]} が無い')
            continue
        text = mark.read_text(encoding="utf-8")
        if not text.startswith(MARK_HEAD) or any(b in text for b in ("<script", "<style", "<text", "href=", "<image")):
            out.append(f'{i["key"]}: 印 {i["mark"]} の形が決まりと違う')
        fills = {c.lower() for c in COLOR_RE.findall(text)}
        want = {i["color"]["deep"].lower(), i["color"]["bright"].lower()}
        if not fills <= want:
            out.append(f'{i["key"]}: 印の色 {sorted(fills - want)} が一覧の deep・bright にない')
    for key, mode, name, fg, bg, ratio in contrast_table(surfaces):
        if ratio < MIN_CONTRAST:
            out.append(f"{key}: 文字の色 {fg} は {mode} の {name}（{bg}）の上で {ratio:.2f}:1（要 {MIN_CONTRAST}:1）")
    return out


def problems_against_logos(logos: Path) -> list[str]:
    """印と色が、ロゴの元の dist/ と colors.json から取り出したものと同じかを確かめる"""
    out: list[str] = []
    colors = json.loads((logos / "colors.json").read_text(encoding="utf-8"))["logos"]
    for i in DATA["items"]:
        svg = logos / "dist" / f'{i["logo"]}.svg'
        m = MARK_RE.search(svg.read_text(encoding="utf-8")) if svg.exists() else None
        if not m:
            out.append(f'{i["key"]}: ロゴの元の {svg} から印を取り出せない')
            continue
        want = f"{MARK_HEAD}{m.group(1)}</svg>\n"
        if (HERE / i["mark"]).read_text(encoding="utf-8") != want:
            out.append(f'{i["key"]}: 印 {i["mark"]} がロゴの元の {svg.name} と違う')
        c = colors[i["logo"]]
        pairs = (("deep", c["light"]["markDeep"]), ("bright", c["light"]["markBright"]),
                 ("text.light", c["light"]["textAccent"]), ("text.dark", c["dark"]["textAccent"]))
        for name, want_color in pairs:
            got = i["color"]
            for part in name.split("."):
                got = got[part]
            if got.lower() != want_color.lower():
                out.append(f'{i["key"]}: 色 {name} が {got}（ロゴの元の colors.json は {want_color}）')
    return out


def problems_in_site(site: Path, current: str, asset_dir: str) -> list[str]:
    """生成済みのページ（site/）に、今の一覧から組んだ並びと印がそのまま入っているかを確かめる"""
    out: list[str] = []
    for lang, page, asset in (("ja", site / "index.html", asset_dir), ("en", site / "en" / "index.html", "../" + asset_dir)):
        text = page.read_text(encoding="utf-8")
        for name, want in (("行き来", nav(current, lang, asset)), ("カード", cards(current, lang, asset))):
            if want not in text:
                out.append(f"{page}: シリーズの{name}が今の一覧と違う")
    for i in DATA["items"]:
        got = site / asset_dir / f'series-{i["key"]}.svg'
        if not got.exists() or got.read_bytes() != (HERE / i["mark"]).read_bytes():
            out.append(f"{got}: 印が一覧のものと違う")
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Hayate シリーズの一覧の検査")
    ap.add_argument("--check", action="store_true", help="一覧を検査する")
    ap.add_argument("--logos", type=Path, help="ロゴの元のリポジトリのフォルダ。あれば、印と色がそれと同じかも調べる")
    args = ap.parse_args(argv)
    if not args.check:
        ap.print_help()
        return 2
    problems = problems_in_data()
    if args.logos:
        problems += problems_against_logos(args.logos)
    for p in problems:
        print(f"NG {p}")
    print(f"{'NG' if problems else 'OK'}: {len(DATA['items'])} 製品、"
          f"{'ロゴの元と照合した' if args.logos else 'ロゴの元とは照合していない'}、問題 {len(problems)} 件")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
