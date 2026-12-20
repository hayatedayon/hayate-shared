# 変更と版の手順

この手順は hayate-shared に適用します。
hayate-shared は共有部品のリポジトリなので、配布するのはコミットだけで、Hayate Reader と Hayate Library が git の `rev` でコミットを固定して取ります。
今は、タグも GitHub のリリースも作らず、crates.io にも出しません。

## 版

- 版は `X.Y.Z` の semver とし、`Cargo.toml` の `[workspace.package]` の `version` を、すべてのクレートで共有します。
- 0.x の間は、公開する API を変えるときと、同じ入力に対する結果を変えるときに Y を上げ（例 `0.1.x` → `0.2.0`）、互換を保つ機能の追加と不具合の修正は Z を上げます。
- 1.0.0 からは、互換を壊す変更で X を、機能の追加で Y を、不具合の修正で Z を上げます。
- 文書・CI・テストだけの変更では、版を上げません。
- 版は Hayate Reader・Hayate Library・Hayate Kumihan の版とは独立で、同じ日に同じ版を出す決まりはありません。

## 使う側が固定して取るコミット

Hayate Reader と Hayate Library は、次のように、`main` に入っているコミットの完全な ID を `rev` に書いて、このリポジトリのクレートを取ります。

```toml
hayate-opds = { git = "https://github.com/hayatedayon/hayate-shared", rev = "<main のコミットの完全な ID>" }
```

- 作業ブランチのコミットなど、`main` に入っていないコミットは、`rev` に書きません。
- `rev` が指すコミットが消えると使う側が取れなくなるので、`main` に入れたコミットは書き換えも消しもせず、`main` に force push もしません。
- 使う側が `rev` を上げるのは、使う側のリポジトリの PR で、そこでビルドとテストが通ることを確かめてからにします。
- 使う側は版ではなく `rev` で固定して取るので、版は、互換性の変化を人が読むための印で、使う側が取るコミットを決めるものではありません。
- 公開する API（`parse_calibre_library`・`open_calibre_library`・`parse_opds_catalog`・`parse_opds2_catalog` と、それらが返す型）を変えるときは、0.x の間は Y を上げ、使う側の直し方を PR の本文とマージコミットの本文に書きます。

## 担当と許可

- ここでいうメンテナーはリポジトリの持ち主（hayatedayon）、使う側は Hayate Reader と Hayate Library です。
- エージェントには、作業ブランチでの変更・コミット・テスト・下書きを任せられます。
- push、PR のマージ、タグの操作、リモートブランチの削除、リポジトリの設定の変更は、メンテナー自身が行うか、メンテナーがその操作を明示的に許可したときだけエージェントが行います。
- 許可は操作のたびに取り、前の許可は次の操作に使いません。

## 変更の入れ方

### 1. 作業ブランチを作る

`main` から `work/<内容>` のブランチを作り、変更をそのブランチにコミットします。

### 2. 文書を更新する

構成、開発コマンド、CI のジョブが変わったら、`README.md`・`README.en.md`・`CONTRIBUTING.md`・`AGENTS.md` を更新します。

### 3. 版を上げる

「版」の節の条件に当たる変更では、その変更の PR の中で、`Cargo.toml` の `[workspace.package]` の `version` を直し、`cargo check --workspace` で `Cargo.lock` にあるクレートの版をそろえて、`chore(release): バージョンを X.Y.Z に上げる` としてコミットします。

### 4. PR を開く

PR のタイトルはマージコミットの件名と同じにし、本文には、「コミットのメッセージ」に従って tsuzuri で書いたマージコミットの本文と同じものを使います。

### 5. マージしてよい条件を確かめる

次の条件をすべて満たしてから、マージに進みます。

- PR の CI がすべて通り、失敗が再実行で通ったときは、最初に落ちた原因を調べます。
- 手元で `cargo +1.96 test --workspace --locked` が通り、`cargo deny check` と `cargo deny --all-features check` も通ります。
- 公開する API か、同じ入力に対する結果を変えた PR は、Y が上がっていて、使う側の直し方が PR の本文にあります。
- `cargo +1.96` が通る最低の Rust の版が、`Cargo.toml` の `rust-version`・CI・README・AGENTS で同じです。

### 6. PR をマージする

メンテナーの確認を取ってから、`gh pr merge --merge --subject "<マージコミットの件名>" --body-file …` でマージコミットを作り、`main` に入れます。
squash や rebase ではマージせず、マージ後は `main` の CI が通ることを確かめます。
`main` は、`CI success` が通らないとマージできないよう保護されているので、マージの前に、PR で `CI success` が通っていることを確かめます。

### 7. 使う側で `rev` を上げる

マージしたコミットを使う側が取り込むときは、使う側のリポジトリに、`rev` を上げる PR を別に作ります。

### 8. 下書きと記録を残す

コミットと PR の下書きと tsuzuri の記録はリポジトリの外に残し、下書きの内容は、公開した本文とそろえます。

## コミットのメッセージ

コミットメッセージは [Conventional Commits 1.0.0](https://www.conventionalcommits.org/ja/v1.0.0/) に従います。

| 型 | 使うとき |
| --- | --- |
| `feat` | クレートの利用者ができることが増える・変わる |
| `fix` | 不具合を直す |
| `perf` | 速さ・メモリを改善する |
| `refactor` | 挙動を変えずにコードを整理する |
| `test` | テストだけを変える |
| `docs` | 文書だけを変える |
| `build` | 依存・ビルドの設定を変える（Dependabot も） |
| `ci` | ワークフローと、CI の検査の設定を変える |
| `chore(release)` | 版を上げる |
| `chore` | クレートにも CI にも入らない設定（`.editorconfig`・`.gitattributes` など） |

- scope は `calibre`・`opds`・`landing`・`ci`・`deps` など変更の範囲を表し、範囲が広いときは省きます。
- 件名は日本語の常体で「〜する」のように言い切る動詞で終え、句点は付けません（例 `fix(opds): 壊れた目録を読んでも落ちないようにする`）。
- ただし Dependabot のコミットの件名は、Dependabot が作る英語です（「Dependabot の PR」）。
- 本文は常体で、何が問題だったか（原因）、どう変えたか、何で確かめたか（テストの種類と件数）を書きます。
- 他のリポジトリから写したコードは、元のリポジトリ・コミット・ファイル・行の範囲と、書き換えた所を、本文に書きます。
- 公開する API や同じ入力に対する結果を変えるなどの破壊的変更には、型の後に `!` を付け、`BREAKING CHANGE:` のフッターを書きます。
- 作業ブランチの履歴もマージコミットを通じて `main` に残るため、すべてのコミットのメッセージを tsuzuri で書き、記録はリポジトリの外に残します（ただし Dependabot のコミットは、「Dependabot の PR」の例外です）。
- fixup など手元だけの一時的なコミットは、push の前にまとめます。
- マージコミットの本文には、主な変更とその理由、確かめた Rust の版とテストの件数を書きます。
- 公開するメッセージや文書から、作業ブランチにしかないコミットや非公開の記録は参照しません。

### エージェントの共著者表記

エージェントが書いたコミットには、メッセージの最後に空行を 1 行挟んで共著者の行を付け、実際に使ったモデルの名前を入れます。
複数のエージェントが関わった場合はそれぞれの行を並べ、Claude の行には、`Claude Opus 5.5` のように先頭が `Claude` のモデル名をそのまま入れます。

| エージェント | 共著者の行 | モデル名の例 |
| --- | --- | --- |
| Claude（Claude Code） | `Co-Authored-By: <モデル名> <noreply@anthropic.com>` | `Claude Opus 5.5` |
| Codex | `Co-Authored-By: <モデル名> (Codex) <noreply@openai.com>` | `GPT-6.2-Sol` |
| Antigravity | `Co-Authored-By: <モデル名> (Antigravity) <noreply@google.com>` | `Gemini 4 Neon` |
| OpenCode | `Co-Authored-By: <モデル名> (OpenCode) <noreply@opencode.ai>` | `Qwen3.8-Flash-Next` |

## 紹介ページのシリーズの欄（landing/）

- `landing/` だけを変える PR は、クレートの公開する API にも結果にも触れないので版を上げず、コミットの scope は `landing` にします。
- 写しは `main` に入っているコミットからだけ作り（`sync.py put` は、`origin/main` に入っていないコミットを断ります）、写しを入れるのは、使う側のリポジトリの PR で行います。
- 一覧や CSS を変えると、写しを持つ紹介ページの見た目が、写しを入れ直したときに変わるので、PR とマージコミットの本文に、何が変わるかと、写しを入れ直す必要を書きます。
- 週 1 回の検査は、`tools/check_landing_copies.py` の `REPOS` に書いたリポジトリの `main` の写しを `sync.py` の `verify` と `stale` で元と照らし、古い写しがあるとリポジトリとファイルを出して失敗します。
- 検査が赤くなったら、出たリポジトリに `sync.py put` で写しを上げる PR を出します。
- 写しを持つリポジトリを増やすときは、`REPOS` に名前と写しの置き場を足します。

## Dependabot の PR

- Dependabot は毎週月曜の 9 時（JST）に、`.github/dependabot.yml` にある依存の種類（Cargo と GitHub Actions）ごとに minor と patch の更新を 1 つの PR にまとめて開き、公開から 7 日たった版だけを提案します。
- minor と patch の PR には、自動マージの設定（`dependabot-auto-merge.yml`）が自動マージを有効にし、`CI success` が通ると GitHub がマージします。
- 自動マージでも人がマージするときでも、マージコミットは件名を PR のタイトル（Dependabot が作る英語の `build(deps): …`）にし、本文は空にします。
- 人が Dependabot のブランチに足すコミットは、ほかのコミットと同じ決まりで書きます。
- CI が落ちた PR は、人が原因を調べてから、マージするかを決めます。
- メジャー更新などの確認が要る更新は、依存の種類ごとに、名前が `-review` で終わるグループの 1 つの PR にまとめて届き、そのままではマージしません。
- 人が変更履歴と破壊的変更を読み、`cargo update --dry-run` の `available` の一覧も使って、作業ブランチで 1 つずつ上げ、上げ終えたら PR を閉じます。
- 更新ごとに PR を立てると、そのたびに CI がまるごと動くので、依存の種類ごとにまとめます。
- セキュリティの修正を含む更新は、毎週のまとめの PR を待たずに入れ、版 `X.Y.Z` の Z を上げます。

## 公開に合わせて足したもの

- 公開したときに、`README.en.md`・`CONTRIBUTING.md`・`SECURITY.md`・`TRADEMARKS.md`・`.github/CODEOWNERS`・Issue と PR のひな形を足しました。
- 公開したあと、`main` の保護と必須の検査（`CI success`）を有効にし、Dependabot の自動マージの設定（`dependabot-auto-merge.yml`）と Dependency review のジョブを足しました。

## 規則の置き場所

- 規則の本体はこの `docs/RELEASING.md` に置き、`AGENTS.md` では、変更の入れ方、コミットメッセージ、版の作業の前に、この文書を読むよう案内します。
- 「コミットのメッセージ」「エージェントの共著者表記」「Dependabot の PR」は、Hayate Reader・Hayate Library・Hayate Kumihan の `docs/RELEASING.md` と同じ考えで書いてあるので、この文書とそれら 3 つの文書のどれかでこれらの節を変えたときは、残りの文書の同じ節も見直します。
