# AGENTS.md（hayate-shared）

hayate-shared は、Hayate Reader と Hayate Library が共有する部品を、Rust のクレートとして置くリポジトリである。
公開しているが、クレートは crates.io に出さない。
Reader と Library は、`main` のコミットを git の `rev` で固定して取るので、ここで変えたものは、使う側が `rev` を上げたときに届く。
このファイルはエージェント向けの要点だけで、このリポジトリの説明は [README.md](README.md) に、変更の入れ方と版の上げ方は [docs/RELEASING.md](docs/RELEASING.md) にある。

## 構成

| 場所 | 役割 |
| --- | --- |
| `crates/hayate-calibre` | Calibre のライブラリの `metadata.db` を、SQLite 本体を使わず、書き換えずに読む。Hayate Kumihan の `calibre.rs` から写した |
| `crates/hayate-opds` | 渡された OPDS の目録（1.x の Atom と 2.0 の JSON）を、通信せずに読み取る。XML の実体を解く `entities.rs` と JSON を解析する `json.rs` を含み、Hayate Kumihan の `export.rs`・`epub.rs`・`formats.rs` から写した |
| `Cargo.toml` | 作業場。版・最低の Rust の版・共通の依存を `[workspace.package]` と `[workspace.dependencies]` に置く |
| `deny.toml` | cargo-deny の設定（勧告・ライセンス・取得元） |
| `tools/install-ci-tools.sh` | CI の検査のツール（betterleaks・actionlint・shellcheck・zizmor）を、版を固定して入れる |
| `.betterleaks.toml` | 秘密情報の検査の設定 |
| `.github/` | CI（`workflows/ci.yml`）・Dependabot（`dependabot.yml`）とその自動マージ（`workflows/dependabot-auto-merge.yml`）の設定、`CODEOWNERS`、Issue と PR のひな形 |
| `README.en.md`・`CONTRIBUTING.md`・`SECURITY.md`・`TRADEMARKS.md` | 公開向けの文書（英語の README、参加の手引き、脆弱性の報告の方法、名称の扱い） |
| `landing/` | Hayate シリーズの紹介ページに載せるシリーズの欄の元で、一覧（`series.json`）と印（`marks/`）と、それらから HTML と CSS を組む `series.py` と、写しを配る `sync.py` と、そのテストを置く |
| `tools/check_landing_copies.py` | `landing/` の写しを持つ各リポジトリの `main` が元と同じかを調べる検査で、週 1 回のワークフロー（`.github/workflows/landing-copies.yml`）と手元の確認に使い、調べる先は `REPOS` に置く。 |
| `docs/RELEASING.md` | 変更の入れ方と版の上げ方 |

## コマンド

```sh
cargo +1.96 check --workspace --locked --all-targets
cargo +1.96 test --workspace --locked
cargo +stable clippy --workspace --all-targets --locked -- -D warnings
cargo +stable fmt --check
cargo deny check                                        # --all-features でも
```

- 変更したら、上のコマンドをすべて通す（CI と同じ検査である）。
- clippy は 1.96 に入っていないので stable で動かし、ビルドとテストは最低の Rust の版（1.96）で動かす。
- `landing/` を変えたら、`python3 landing/series.py --check` と `python3 -m unittest discover -s landing` を通す（CI の Landing ジョブと同じ検査である）。
- `tools/` の検査を変えたら、`python3 -m unittest discover -s tools` を通す（CI の Landing ジョブと同じ検査である）。
- 検査のツール（betterleaks・actionlint・shellcheck・zizmor）は `tools/install-ci-tools.sh` が、版を固定して公式のリリースから入れて SHA-256 を照合するので、上げるときは版・資産の名前・SHA-256 を一緒に直す。
- GitHub Actions は commit SHA で固定し、`dtolnay/rust-toolchain` だけは、タグが無く `@stable` のブランチは書き換えられるので、その `master` ブランチのコミットで固定して `toolchain:` を入力で渡す。
- 依存の更新は Dependabot が毎週 PR で届け、minor と patch は `CI success` が通ると自動でマージされ、名前が `-review` で終わるグループなどの確認が要るものは、人が確かめて上げる（[docs/RELEASING.md](docs/RELEASING.md) の「Dependabot の PR」）。
- `target/`（Cargo のビルドの成果物）と `.tools/`（`tools/install-ci-tools.sh` が入れる検査ツール）は手で編集せず、Git に入れない。

## 必ず守ること

- 他のリポジトリから写したコードは、元のリポジトリ・コミット・ファイル・行の範囲をコミットメッセージに書き、元から書き換えた所があれば、何をなぜ書き換えたかも書く。
- Calibre の `metadata.db` と OPDS の目録は信頼できない入力なので、細工されたものを読んでも、意図しないファイルの読み取り・外部通信・メモリや CPU の枯渇・パニックによる異常終了が起きないようにする。
- 読み取る大きさと数には上限を置き（`MAX_DB_BYTES`・`MAX_ROWS`・`MAX_OPDS_BYTES`・`MAX_OPDS_ENTRIES` など）、新しい読み取りにも同じ種類の上限を置き、上限を緩めるときは理由をコミットメッセージに書く。
- 入力から届く場所に、`unwrap`・`expect`・範囲外になりうる添字を置かない。
- XML の実体は定義済みの 5 つと数値参照だけを解き、DOCTYPE で宣言された実体は展開しない（`crates/hayate-opds/src/entities.rs` の `decode_entities`）。
- クレートはネットワークに出ず、ファイルに書き込まない。
- `hayate-opds` は渡されたバイト列だけを読み、`hayate-calibre` の `open_calibre_library` は渡されたディレクトリの `metadata.db` と `metadata.db-wal` だけを読む。
- このリポジトリのコードに `unsafe` は無く、足さない。
- `landing/marks/` の印と `series.json` の色は、ロゴの元のリポジトリの SVG と `colors.json` から取り出した値なので、このリポジトリで描き直さず、元が変わったときに取り出し直して、`--logos` で同じことを確かめる。
- 一行の説明は、`|` もタグも入れない 1 文で、日本語は 40 字、英語は 70 字までにする（4 枚のカードの高さをそろえ、文節の途中で折り返さないため、`series.py --check` が止める）。
- 公開している型と関数（`parse_calibre_library`・`open_calibre_library`・`parse_opds_catalog`・`parse_opds2_catalog` と、それらが返す型）を変えると、使う側が `rev` を上げたときに壊れるので、変えるときは版 `X.Y.Z` の Y を上げ、使う側の直し方を PR とマージコミットの本文に書く（[docs/RELEASING.md](docs/RELEASING.md) の「使う側が固定して取るコミット」）。
- 各クレートの `Cargo.toml` の `publish = false` は外さず、新しいクレートにも付けて、crates.io に出さない。
- 最低の Rust の版は 1.96 で、`Cargo.toml` の `rust-version`・CI の Test ジョブ・README・このファイルで同じ値にそろえ、上げるのは依存の更新に必要になったときだけで、必要な最小の値にする。
- 依存を足すときは `cargo deny check` と `cargo deny --all-features check` を通し、`deny.toml` のライセンスの許可は MIT のバイナリの中で再配布できるものだけにして広げず、強いコピーレフトや OSI でないライセンスの依存は足さない。
- 依存を足した理由は、`Cargo.toml` のコメントに書く。
- 公開リポジトリなので、コード・コメント・文書・コミットメッセージ・PR に、リポジトリの外にある非公開の記録への言及（番号を含む）と、個人の情報を書かない。
- 作業の前からあるファイルやディレクトリを消したり上書きしたりせず、自分が作ったと確かめられるものだけを片付ける。
- `.yomiyasu/` と `*.tsuzuri/` は消さず、動かさず、`rm -rf` と `git clean` を使う前には、対象の中身を確かめる。

## 書き方

- UTF-8・LF・インデントは `.editorconfig` に、Rust の書式は `cargo +stable fmt` に従う。
- コメントは日本語で、なぜそう書いたかを説明する短い段落にし、写した英語のコメントは、その箇所を大きく直すときに日本語にして、小さな直しでは周りに合わせて英語のままにする。
- テストは各モジュールの `#[cfg(test)]` に置き、写したテストは消さず、変更に合わせて追加して直す。
- 日本語の文書（`README.md`・`docs/*.md`・このファイルなど）を書く・直すときは [tsuzuri](https://github.com/MaryCache/tsuzuri)（スキル）で行い、新しく書く文章は「書く」、既存の文章を直すときは「人の文を読む」の手順に従って、文をまとめて書いてから記録せず、一文ずつ執筆意図を先に決める。
- 言い回しの硬さは読み手で決め（利用者向けは「読める」「使える」のような平易な言い方、仕様や手順は正確さを優先）、yomiyasu による推敲は tsuzuri の手順の中で行い、yomiyasu だけで済ませない。
- tsuzuri の記録（`*.tsuzuri/`）はコミットせず、リポジトリの外に残す。

## リリースとコミット

- 変更の入れ方、コミットメッセージ、版の作業の前に、[変更と版の手順](docs/RELEASING.md) を読む。
- コミットメッセージは Conventional Commits で、作業ブランチの途中のものも含めてすべて tsuzuri で書き、記録はリポジトリの外に残す（Dependabot のコミットと自動マージのコミットは、docs/RELEASING.md の「Dependabot の PR」の例外）。
- エージェントが書いたコミットには、本文の後に空行を 1 行挟んで `Co-Authored-By` の行を付け（形は docs/RELEASING.md の「エージェントの共著者表記」）、`git commit --amend` や `git rebase` でメッセージが変わるときも残っていることを確かめる。
- push、PR のマージ、タグの操作、リモートブランチの削除、リポジトリの設定の変更は、メンテナー（docs/RELEASING.md の「担当と許可」にある、リポジトリの持ち主）の許可を操作のたびに取る。
- 使う側が `rev` で固定して取るので、`main` に入れたコミットは書き換えず、`main` に force push しない。
